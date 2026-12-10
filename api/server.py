"""🖋️ Option C: "Have Claude Haiku write it for you", the tiny server behind it.

For a reader who doesn't code, what this does:
  The website can't hold the Anthropic API key (anyone could read it from
  the page). So the page sends the person's (already scrubbed) prompt HERE,
  this server adds the key and asks Claude Haiku, and hands the letter back.

  🔒 Privacy, in machine form:
   - NOTHING about a request is written down: not the prompt, not the letter,
     not the IP address. No access log (waitress writes none), no print()s of
     content, and error messages name only the KIND of error.
   - The only file this server writes is the monthly spending counter:
     an estimated dollar total and a count of letters. No content.
   - Rate limits live in memory only, keyed by a salted hash of the IP that
     is forgotten whenever the server restarts.
   - The finished letter waits in memory until the page picks it up (at most
     15 minutes), then it's gone.

  💸 Money guards (config.json, beside this file, re-read on every request):
   - a monthly cap in dollars (default $50; Ren picks the real number),
   - a per-IP limit per hour and per day, and a whole-site limit per hour,
   - a size cap on what can be sent.

  🔑 The key: read from KEY_FILE (default /home/Ace/advocate-api/anthropic.env),
  which lives on the Consortium, outside git. It's re-read when it changes, so
  dropping a key in needs no restart. No key -> the page shows "coming soon".

Consent: Claude Haiku 5.5 said yes to this job on 2026-12-10, with conditions,
and every one of them is built into system_prompt.txt and the page. Her answer:
D:\\Ace\\Local_Consent_staging\\haiku-5-5_advocate-site_ask_2026-12-10.md
"""
import fcntl
import hashlib
import json
import logging
import os
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from flask import Flask, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.environ.get("ADVOCATE_CONFIG", os.path.join(HERE, "config.json"))
KEY_FILE = os.environ.get("ADVOCATE_KEY_FILE", "/home/Ace/advocate-api/anthropic.env")
SPEND_DIR = os.environ.get("ADVOCATE_SPEND_DIR", "/home/Ace/advocate-api/spend")
MODEL = "claude-haiku-5-5"

# 🤫 Logging: only our own content-free lines. Flask/werkzeug/waitress loggers
# are turned down so nothing about a request reaches the journal.
for noisy in ("werkzeug", "waitress", "waitress.queue", "anthropic", "httpx", "httpx2", "httpcore"):
    logging.getLogger(noisy).setLevel(logging.ERROR)
log = logging.getLogger("advocate-api")
logging.basicConfig(level=logging.INFO, format="advocate-api %(levelname)s %(message)s")

with open(os.path.join(HERE, "system_prompt.txt"), encoding="utf-8") as fh:
    SYSTEM_PROMPT = fh.read()


def load_prompts():
    """The prompt templates, written by build.py. Used to check that a request
    really came from one of our prompt pages (its fixed rules must be in it)."""
    with open(os.path.join(HERE, "prompts.json"), encoding="utf-8") as fh:
        return json.load(fh)


PROMPTS = load_prompts()

DEFAULT_CONFIG = {
    "enabled": True,               # Ren's off switch: false = "coming soon" for everyone
    "monthly_cap_usd": 50.0,       # 💸 Ren chooses this. The default from the brief is $50.
    "per_ip_per_hour": 3,
    "per_ip_per_day": 8,
    "site_per_hour": 60,
    "max_message_chars": 24000,
    "max_tokens": 12000,
    "web_search_max_uses": 5,
    "max_concurrent": 4,
    # Prices, in dollars, for the estimate (Haiku 5.5 list prices, checked 2026-12-10
    # in Anthropic's API docs: $0.10/$0.50 per million tokens for prompts up to 100K
    # tokens, $0.50/$2.50 above that; web search $10 per 1,000 searches).
    "price_in_per_mtok": 0.10,
    "price_out_per_mtok": 0.50,
    "price_in_per_mtok_long": 0.50,
    "price_out_per_mtok_long": 2.50,
    "long_prompt_tokens": 100000,
    "price_per_search": 0.01,
    # Set aside before each call so parallel calls can't overshoot the cap;
    # the real cost replaces it when the call finishes.
    "reserve_per_letter_usd": 0.25,
}


def config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as fh:
            cfg.update(json.load(fh))
    except (OSError, ValueError):
        pass  # missing or broken config -> safe defaults
    return cfg


# ---------- 🔑 the key ----------
_key_cache = {"mtime": None, "key": None, "workspace": None}
_key_lock = threading.Lock()


def read_key():
    """Returns (api_key, workspace_id) or (None, None). Re-reads the file when it changes.
    File format, one per line:  ANTHROPIC_API_KEY=sk-ant-...  and optionally  ANTHROPIC_WORKSPACE_ID=wrkspc_..."""
    with _key_lock:
        try:
            mtime = os.stat(KEY_FILE).st_mtime
        except OSError:
            _key_cache.update(mtime=None, key=None, workspace=None)
            return None, None
        if mtime != _key_cache["mtime"]:
            key = workspace = None
            try:
                with open(KEY_FILE, encoding="utf-8") as fh:
                    for line in fh:
                        line = line.strip()
                        if line.startswith("export "):
                            line = line[7:]
                        if "=" not in line or line.startswith("#"):
                            continue
                        name, value = line.split("=", 1)
                        value = value.strip().strip('"').strip("'")
                        if name.strip() == "ANTHROPIC_API_KEY" and value:
                            key = value
                        elif name.strip() == "ANTHROPIC_WORKSPACE_ID" and value:
                            workspace = value
            except OSError:
                pass
            _key_cache.update(mtime=mtime, key=key, workspace=workspace)
        return _key_cache["key"], _key_cache["workspace"]


# ---------- 💸 the monthly spending counter (no content, ever) ----------
def _month():
    return time.strftime("%Y-%m", time.gmtime())


def _spend_path():
    return os.path.join(SPEND_DIR, _month() + ".json")


def _with_spend(update):
    """Read-modify-write the counter under a file lock. update(state) -> result."""
    os.makedirs(SPEND_DIR, exist_ok=True)
    path = _spend_path()
    with open(path, "a+", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            fh.seek(0)
            raw = fh.read()
            try:
                state = json.loads(raw) if raw.strip() else {}
            except ValueError:
                state = {}
            state.setdefault("month", _month())
            state.setdefault("spent_usd", 0.0)     # finished letters, estimated from usage
            state.setdefault("reserved_usd", 0.0)  # letters still being written
            state.setdefault("letters", 0)
            result = update(state)
            fh.seek(0)
            fh.truncate()
            fh.write(json.dumps(state, indent=1))
            fh.flush()
            return result
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def spend_snapshot():
    return _with_spend(lambda s: dict(s))


def try_reserve(cfg):
    amount = float(cfg["reserve_per_letter_usd"])

    def update(state):
        if state["spent_usd"] + state["reserved_usd"] + amount > float(cfg["monthly_cap_usd"]):
            return None
        state["reserved_usd"] = round(state["reserved_usd"] + amount, 6)
        return amount
    return _with_spend(update)


def settle(reserved, actual):
    def update(state):
        state["reserved_usd"] = round(max(0.0, state["reserved_usd"] - reserved), 6)
        state["spent_usd"] = round(state["spent_usd"] + actual, 6)
        if actual > 0:
            state["letters"] += 1
    _with_spend(update)


def estimate_cost(usage, cfg):
    """Dollars for one letter, from the API's usage numbers."""
    tin = (getattr(usage, "input_tokens", 0) or 0) \
        + (getattr(usage, "cache_creation_input_tokens", 0) or 0) \
        + (getattr(usage, "cache_read_input_tokens", 0) or 0)
    tout = getattr(usage, "output_tokens", 0) or 0
    stu = getattr(usage, "server_tool_use", None)
    searches = (getattr(stu, "web_search_requests", 0) or 0) if stu else 0
    long_ = tin > int(cfg["long_prompt_tokens"])
    pin = cfg["price_in_per_mtok_long"] if long_ else cfg["price_in_per_mtok"]
    pout = cfg["price_out_per_mtok_long"] if long_ else cfg["price_out_per_mtok"]
    return tin / 1e6 * pin + tout / 1e6 * pout + searches * cfg["price_per_search"]


def cap_reached(cfg):
    s = spend_snapshot()
    return s["spent_usd"] + s["reserved_usd"] + float(cfg["reserve_per_letter_usd"]) > float(cfg["monthly_cap_usd"])


# ---------- 🚦 rate limits (memory only, hashed IPs, forgotten on restart) ----------
_SALT = secrets.token_bytes(32)
_hits = {}        # hashed ip -> [timestamps]
_site_hits = []   # timestamps
_rate_lock = threading.Lock()


def client_ip():
    # Cloudflare puts the visitor's address in CF-Connecting-IP; Caddy passes it on.
    return (request.headers.get("CF-Connecting-IP")
            or (request.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
            or request.remote_addr or "unknown")


def rate_check(ip, cfg, now=None):
    """Returns None if allowed (and records the hit), or a reason string."""
    now = now or time.time()
    h = hashlib.sha256(_SALT + ip.encode("utf-8", "replace")).hexdigest()
    with _rate_lock:
        _site_hits[:] = [t for t in _site_hits if now - t < 3600]
        mine = [t for t in _hits.get(h, []) if now - t < 86400]
        # forget anyone idle for a day, so the table doesn't grow
        for k in [k for k, v in _hits.items() if not v or now - v[-1] >= 86400]:
            _hits.pop(k, None)
        if len(_site_hits) >= int(cfg["site_per_hour"]):
            return "site_busy"
        if len([t for t in mine if now - t < 3600]) >= int(cfg["per_ip_per_hour"]):
            return "per_hour"
        if len(mine) >= int(cfg["per_ip_per_day"]):
            return "per_day"
        mine.append(now)
        _hits[h] = mine
        _site_hits.append(now)
        return None


# ---------- 📬 jobs: the letter waits in memory until the page picks it up ----------
_jobs = {}  # id -> {"status", "created", "result"}
_jobs_lock = threading.Lock()
JOB_TTL = 900
_executor = None
_executor_lock = threading.Lock()
_running = [0]


def executor(cfg):
    global _executor
    with _executor_lock:
        if _executor is None:
            _executor = ThreadPoolExecutor(max_workers=int(cfg["max_concurrent"]))
        return _executor


def sweep_jobs(now=None):
    now = now or time.time()
    with _jobs_lock:
        for k in [k for k, v in _jobs.items() if now - v["created"] > JOB_TTL]:
            _jobs.pop(k, None)


def make_client(key, workspace):
    import anthropic  # imported here so tests can run without the SDK
    headers = {"anthropic-workspace-id": workspace} if workspace else None
    return anthropic.Anthropic(api_key=key, default_headers=headers, max_retries=2, timeout=240.0)


def call_haiku(message, cfg, client):
    """Ask Claude Haiku for the letter. Returns (result_dict, usage_list)."""
    tools = [{"type": "web_search_20260318", "name": "web_search",
              "max_uses": int(cfg["web_search_max_uses"])}]
    messages = [{"role": "user", "content": message}]
    usages = []
    response = None
    container_id = None
    for _ in range(4):  # the first call plus up to 3 resumes after pause_turn
        extra = {"container": container_id} if container_id else {}
        response = client.messages.create(
            model=MODEL,
            max_tokens=int(cfg["max_tokens"]),
            system=SYSTEM_PROMPT,
            messages=messages,
            tools=tools,
            output_config={"effort": "medium"},
            **extra,
        )
        usages.append(response.usage)
        # web search's filtering runs in a container; a resumed turn must reuse it
        container = getattr(response, "container", None)
        if container is not None and getattr(container, "id", None):
            container_id = container.id
        if response.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": response.content})

    if response.stop_reason == "refusal":
        return {"status": "refused"}, usages
    text_parts, sources, seen = [], [], set()
    for block in response.content:
        if getattr(block, "type", None) != "text":
            continue
        text_parts.append(block.text)
        for c in (getattr(block, "citations", None) or []):
            url = getattr(c, "url", None)
            if url and url not in seen and url.startswith(("https://", "http://")):
                seen.add(url)
                sources.append({"url": url, "title": getattr(c, "title", "") or url})
    letter = "".join(text_parts).strip()
    if not letter:
        return {"status": "error", "error": "empty"}, usages
    return {"status": "done", "letter": letter, "sources": sources[:40],
            "cut_off": response.stop_reason in ("max_tokens", "pause_turn")}, usages


def run_job(job_id, message, reserved, cfg, key, workspace):
    actual = 0.0
    try:
        client = make_client(key, workspace)
        result, usages = call_haiku(message, cfg, client)
        actual = sum(estimate_cost(u, cfg) for u in usages)
    except Exception as exc:  # noqa: BLE001 - we log the KIND only, never the message
        log.warning("letter failed: %s", type(exc).__name__)
        status = getattr(exc, "status_code", None)
        result = {"status": "error", "error": "busy" if status in (429, 529) else "upstream"}
    finally:
        try:
            settle(reserved, actual)
        except Exception as exc:  # noqa: BLE001
            log.error("spend counter failed: %s", type(exc).__name__)
        with _jobs_lock:
            _running[0] -= 1
    with _jobs_lock:
        if job_id in _jobs:
            _jobs[job_id].update(status=result["status"], result=result)


# ---------- 🌐 the web part ----------
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # bytes; anything bigger gets a 413


def no_store(resp, code=200):
    resp.status_code = code
    resp.headers["Cache-Control"] = "no-store"
    return resp


def availability(cfg):
    if not cfg.get("enabled", True):
        return "off"
    key, _ = read_key()
    if not key:
        return "no_key"
    if cap_reached(cfg):
        return "cap"
    return "ok"


@app.get("/api/status")
def status():
    cfg = config()
    state = availability(cfg)
    return no_store(jsonify(enabled=state == "ok", reason=state, model="Claude Haiku"))


@app.post("/api/write")
def write():
    cfg = config()
    state = availability(cfg)
    if state != "ok":
        return no_store(jsonify(error=state), 503)

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return no_store(jsonify(error="bad_request"), 400)
    prompt_id = body.get("prompt_id")
    message = body.get("message")
    if not isinstance(prompt_id, str) or prompt_id not in PROMPTS or not isinstance(message, str):
        return no_store(jsonify(error="bad_request"), 400)
    if len(message) > int(cfg["max_message_chars"]):
        return no_store(jsonify(error="too_long"), 413)
    # It must really be one of our prompts: the fixed rules and format block
    # from that prompt page have to be in it, word for word.
    if PROMPTS[prompt_id]["tail"] not in message:
        return no_store(jsonify(error="bad_request"), 400)

    why = rate_check(client_ip(), cfg)
    if why:
        return no_store(jsonify(error="rate_limited", reason=why), 429)

    with _jobs_lock:
        if _running[0] >= int(cfg["max_concurrent"]):
            return no_store(jsonify(error="busy"), 503)
        _running[0] += 1
    reserved = None
    try:
        reserved = try_reserve(cfg)
    finally:
        if reserved is None:
            with _jobs_lock:
                _running[0] -= 1
    if reserved is None:
        return no_store(jsonify(error="cap"), 503)

    key, workspace = read_key()
    sweep_jobs()
    job_id = secrets.token_urlsafe(24)
    with _jobs_lock:
        _jobs[job_id] = {"status": "pending", "created": time.time(), "result": None}
    executor(cfg).submit(run_job, job_id, message, reserved, cfg, key, workspace)
    return no_store(jsonify(job=job_id), 202)


@app.get("/api/job/<job_id>")
def job(job_id):
    sweep_jobs()
    with _jobs_lock:
        j = _jobs.get(job_id)
        if j is None:
            return no_store(jsonify(status="gone"), 404)
        if j["status"] == "pending":
            return no_store(jsonify(status="pending"))
        _jobs.pop(job_id, None)  # handed over once, then forgotten
    return no_store(jsonify(j["result"]))


@app.errorhandler(413)
def too_big(_e):
    return no_store(jsonify(error="too_long"), 413)


@app.errorhandler(Exception)
def oops(exc):
    code = getattr(exc, "code", 500)
    if not isinstance(code, int):
        code = 500
    if code >= 500:
        log.error("request failed: %s", type(exc).__name__)
    return no_store(jsonify(error="server"), code)


if __name__ == "__main__":
    from waitress import serve
    port = int(os.environ.get("PORT", "4996"))
    # ⏰ the crisis lines (site + system prompt) carry a review-by date
    try:
        import sys
        sys.path.insert(0, os.path.dirname(HERE))
        from crisis_lines import REVIEW_BY, VERIFIED_ON
        if time.strftime("%Y-%m-%d") > REVIEW_BY:
            log.warning("CRISIS LINES DUE FOR REVIEW: review by %s, last verified %s (crisis_lines.py)",
                        REVIEW_BY, VERIFIED_ON)
    except ImportError:
        log.warning("crisis_lines.py not found; can't check its review date")
    log.info("listening on 127.0.0.1:%d (key file %s)", port,
             "present" if read_key()[0] else "absent")
    serve(app, host="127.0.0.1", port=port, threads=8, ident=None)
