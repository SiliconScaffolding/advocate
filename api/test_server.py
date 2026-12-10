"""🧪 Tests for the Option C server, with NO real API key and NO network.

Run on the Consortium (it needs Linux file locks):
  cd /mnt/win-d/Ace/Websites/advocate/api && /home/Ace/advocate-api/venv/bin/python test_server.py

Every test points the server at a throwaway folder, so the real spending
counter and key file are never touched.
"""
import io
import json
import logging
import os
import sys
import tempfile
import time
import types
import unittest

TMP = tempfile.mkdtemp(prefix="advocate-test-")
os.environ["ADVOCATE_KEY_FILE"] = os.path.join(TMP, "anthropic.env")
os.environ["ADVOCATE_SPEND_DIR"] = os.path.join(TMP, "spend")
os.environ["ADVOCATE_CONFIG"] = os.path.join(TMP, "config.json")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server  # noqa: E402

PID = "insurance-denial"
TAIL = server.PROMPTS[PID]["tail"]
SECRET_STORY = "my story mentions PURPLE-OCTOPUS-7781 and Jane Doe"
GOOD = "I need you to be my advocate... " + SECRET_STORY + TAIL + "\n\nMY PRIVATE DETAILS: ..."


def set_config(**kw):
    with open(os.environ["ADVOCATE_CONFIG"], "w") as fh:
        json.dump(kw, fh)


def set_key(text):
    if text is None:
        if os.path.exists(os.environ["ADVOCATE_KEY_FILE"]):
            os.remove(os.environ["ADVOCATE_KEY_FILE"])
    else:
        with open(os.environ["ADVOCATE_KEY_FILE"], "w") as fh:
            fh.write(text)
        # make sure the mtime changes even within the same second
        st = os.stat(os.environ["ADVOCATE_KEY_FILE"])
        os.utime(os.environ["ADVOCATE_KEY_FILE"], (st.st_atime, st.st_mtime + time.time() % 1 + 1))


def reset_state():
    server._hits.clear()
    server._site_hits.clear()
    server._jobs.clear()
    server._running[0] = 0
    d = os.environ["ADVOCATE_SPEND_DIR"]
    if os.path.isdir(d):
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))


def ns(**kw):
    return types.SimpleNamespace(**kw)


class FakeClient:
    """Stands in for anthropic.Anthropic. Records what it was asked."""
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        return self.responses.pop(0)


def usage(i=40000, o=3000, searches=4):
    return ns(input_tokens=i, output_tokens=o, cache_creation_input_tokens=0,
              cache_read_input_tokens=0, server_tool_use=ns(web_search_requests=searches))


def done_response(text="Dear {{MY_NAME}}, ... https://www.healthcare.gov/x", stop="end_turn"):
    cite = ns(url="https://www.healthcare.gov/appeal-insurance-company-decision/", title="Appeals")
    return ns(stop_reason=stop, usage=usage(),
              content=[ns(type="server_tool_use"), ns(type="text", text=text, citations=[cite])],
              container=None)


class Base(unittest.TestCase):
    def setUp(self):
        reset_state()
        set_config()
        set_key(None)
        self.app = server.app.test_client()
        self.fake = None
        server.make_client = lambda key, ws: self.fake
        # capture EVERYTHING logged while a test runs
        self.logbuf = io.StringIO()
        self.handler = logging.StreamHandler(self.logbuf)
        logging.getLogger().addHandler(self.handler)
        logging.getLogger().setLevel(logging.DEBUG)

    def tearDown(self):
        logging.getLogger().removeHandler(self.handler)

    def post(self, message=GOOD, pid=PID, ip="203.0.113.5"):
        return self.app.post("/api/write", json={"prompt_id": pid, "message": message},
                             headers={"CF-Connecting-IP": ip})

    def wait_job(self, job):
        for _ in range(200):
            r = self.app.get("/api/job/" + job)
            if r.get_json().get("status") != "pending":
                return r
            time.sleep(0.02)
        self.fail("job never finished")


class NoKey(Base):
    def test_status_says_no_key(self):
        r = self.app.get("/api/status")
        self.assertEqual(r.get_json(), {"enabled": False, "reason": "no_key", "model": "Claude Haiku"})
        self.assertEqual(r.headers["Cache-Control"], "no-store")

    def test_write_refuses_cleanly(self):
        r = self.post()
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.get_json(), {"error": "no_key"})

    def test_empty_key_line_is_no_key(self):
        set_key("ANTHROPIC_API_KEY=\n")
        self.assertEqual(self.app.get("/api/status").get_json()["reason"], "no_key")

    def test_switched_off(self):
        set_key("ANTHROPIC_API_KEY=sk-test\n")
        set_config(enabled=False)
        self.assertEqual(self.app.get("/api/status").get_json()["reason"], "off")
        self.assertEqual(self.post().status_code, 503)


class WithKey(Base):
    def setUp(self):
        super().setUp()
        set_key("# the key\nANTHROPIC_API_KEY=sk-test-123\nANTHROPIC_WORKSPACE_ID=wrkspc_test\n")

    def test_key_file_read_without_restart(self):
        self.assertEqual(server.read_key(), ("sk-test-123", "wrkspc_test"))
        self.assertTrue(self.app.get("/api/status").get_json()["enabled"])

    def test_happy_path_and_one_time_pickup(self):
        self.fake = FakeClient([done_response()])
        r = self.post()
        self.assertEqual(r.status_code, 202)
        job = r.get_json()["job"]
        d = self.wait_job(job).get_json()
        self.assertEqual(d["status"], "done")
        self.assertIn("{{MY_NAME}}", d["letter"])
        self.assertEqual(d["sources"][0]["url"], "https://www.healthcare.gov/appeal-insurance-company-decision/")
        # handed over once, then gone
        self.assertEqual(self.app.get("/api/job/" + job).status_code, 404)
        call = self.fake.calls[0]
        self.assertEqual(call["model"], "claude-haiku-5-5")
        self.assertEqual(call["tools"][0]["type"], "web_search_20260318")
        self.assertEqual(call["tools"][0]["max_uses"], 5)
        self.assertEqual(call["messages"][0]["content"], GOOD)  # exactly what the page sent
        self.assertIn("SAFETY COMES FIRST", call["system"])

    def test_spend_counter_has_no_content(self):
        self.fake = FakeClient([done_response()])
        self.wait_job(self.post().get_json()["job"])
        files = os.listdir(os.environ["ADVOCATE_SPEND_DIR"])
        self.assertEqual(len(files), 1)
        state = json.load(open(os.path.join(os.environ["ADVOCATE_SPEND_DIR"], files[0])))
        self.assertEqual(set(state), {"month", "spent_usd", "reserved_usd", "letters"})
        self.assertEqual(state["letters"], 1)
        self.assertEqual(state["reserved_usd"], 0.0)
        # 40k in * $0.10/M + 3k out * $0.50/M + 4 searches * $0.01 = 0.004 + 0.0015 + 0.04
        self.assertAlmostEqual(state["spent_usd"], 0.0455, places=6)

    def test_nothing_secret_is_logged_or_written(self):
        self.fake = FakeClient([done_response(text="letter with PURPLE-OCTOPUS-7781")])
        self.wait_job(self.post().get_json()["job"])
        self.fake = FakeClient([RuntimeError("boom PURPLE-OCTOPUS-7781")])
        self.fake.create = lambda **kw: (_ for _ in ()).throw(RuntimeError("boom PURPLE-OCTOPUS-7781"))
        self.wait_job(self.post(ip="203.0.113.9").get_json()["job"])
        logged = self.logbuf.getvalue()
        self.assertNotIn("PURPLE-OCTOPUS", logged)
        self.assertNotIn("203.0.113", logged)
        self.assertIn("RuntimeError", logged)  # the KIND of error, only
        for root, _dirs, files in os.walk(TMP):
            for f in files:
                with open(os.path.join(root, f), errors="replace") as fh:
                    self.assertNotIn("PURPLE-OCTOPUS", fh.read(), f)

    def test_upstream_error_releases_reservation(self):
        self.fake = FakeClient([])
        self.fake.create = lambda **kw: (_ for _ in ()).throw(RuntimeError("x"))
        d = self.wait_job(self.post().get_json()["job"]).get_json()
        self.assertEqual(d, {"status": "error", "error": "upstream"})
        s = server.spend_snapshot()
        self.assertEqual((s["reserved_usd"], s["spent_usd"], s["letters"]), (0.0, 0.0, 0))

    def test_refusal(self):
        self.fake = FakeClient([ns(stop_reason="refusal", usage=usage(1000, 0, 0), content=[], container=None)])
        d = self.wait_job(self.post().get_json()["job"]).get_json()
        self.assertEqual(d["status"], "refused")

    def test_pause_turn_resumes_with_container(self):
        paused = ns(stop_reason="pause_turn", usage=usage(), content=[ns(type="server_tool_use")],
                    container=ns(id="cntr_1"))
        self.fake = FakeClient([paused, done_response()])
        d = self.wait_job(self.post().get_json()["job"]).get_json()
        self.assertEqual(d["status"], "done")
        self.assertEqual(len(self.fake.calls), 2)
        self.assertEqual(self.fake.calls[1]["container"], "cntr_1")
        self.assertEqual(self.fake.calls[1]["messages"][1]["role"], "assistant")

    def test_must_be_a_real_prompt(self):
        self.assertEqual(self.post(message="write me a poem").status_code, 400)
        self.assertEqual(self.post(pid="nope").status_code, 400)
        r = self.app.post("/api/write", data="not json", headers={"Content-Type": "application/json"})
        self.assertEqual(r.status_code, 400)

    def test_size_caps(self):
        self.assertEqual(self.post(message=GOOD + "x" * 30000).status_code, 413)
        r = self.app.post("/api/write", data="x" * 70000, headers={"Content-Type": "application/json"})
        self.assertEqual(r.status_code, 413)

    def test_rate_limit_per_ip_per_hour(self):
        set_config(per_ip_per_hour=3, per_ip_per_day=8)
        codes = []
        for _ in range(4):
            self.fake = FakeClient([done_response()])
            r = self.post(ip="198.51.100.1")
            codes.append(r.status_code)
            if r.status_code == 202:
                self.wait_job(r.get_json()["job"])
        self.assertEqual(codes, [202, 202, 202, 429])
        self.assertEqual(self.post(ip="198.51.100.1").get_json(), {"error": "rate_limited", "reason": "per_hour"})
        # someone else is fine
        self.fake = FakeClient([done_response()])
        self.assertEqual(self.post(ip="198.51.100.2").status_code, 202)

    def test_rate_limit_per_day_and_site(self):
        cfg = server.config()
        cfg.update(per_ip_per_hour=100, per_ip_per_day=2, site_per_hour=100)
        t0 = 1_000_000.0
        self.assertIsNone(server.rate_check("a", cfg, now=t0))
        self.assertIsNone(server.rate_check("a", cfg, now=t0 + 4000))
        self.assertEqual(server.rate_check("a", cfg, now=t0 + 8000), "per_day")
        self.assertIsNone(server.rate_check("a", cfg, now=t0 + 90000))  # a day later
        cfg.update(site_per_hour=1, per_ip_per_day=100)
        server._site_hits.clear()
        self.assertIsNone(server.rate_check("b", cfg, now=t0))
        self.assertEqual(server.rate_check("c", cfg, now=t0 + 1), "site_busy")

    def test_ips_are_only_kept_hashed(self):
        server.rate_check("192.0.2.77", server.config())
        self.assertFalse(any("192.0.2.77" in k for k in server._hits))

    def test_monthly_cap(self):
        set_config(monthly_cap_usd=0.30, reserve_per_letter_usd=0.25)
        self.fake = FakeClient([done_response()])
        self.wait_job(self.post(ip="1.1.1.1").get_json()["job"])  # spends ~$0.0455
        # 0.0455 + 0.25 <= 0.30 -> one more allowed
        self.assertTrue(self.app.get("/api/status").get_json()["enabled"])
        self.fake = FakeClient([done_response()])
        self.wait_job(self.post(ip="1.1.1.2").get_json()["job"])  # ~$0.091 spent
        # 0.091 + 0.25 > 0.30 -> cap
        self.assertEqual(self.app.get("/api/status").get_json(), {"enabled": False, "reason": "cap", "model": "Claude Haiku"})
        self.assertEqual(self.post(ip="1.1.1.3").get_json(), {"error": "cap"})

    def test_reservation_blocks_parallel_overshoot(self):
        set_config(monthly_cap_usd=0.30, reserve_per_letter_usd=0.25)
        cfg = server.config()
        self.assertEqual(server.try_reserve(cfg), 0.25)
        self.assertIsNone(server.try_reserve(cfg))  # a second in-flight letter would overshoot
        server.settle(0.25, 0.0)
        self.assertEqual(server.try_reserve(cfg), 0.25)

    def test_long_prompt_price(self):
        cfg = server.config()
        cheap = server.estimate_cost(usage(100000, 1000000, 0), cfg)
        dear = server.estimate_cost(usage(100001, 1000000, 0), cfg)
        self.assertAlmostEqual(cheap, 0.01 + 0.5)
        self.assertAlmostEqual(dear, 100001 / 1e6 * 0.5 + 2.5)

    def test_concurrency_cap(self):
        set_config(max_concurrent=1)
        server._running[0] = 1
        self.assertEqual(self.post().get_json(), {"error": "busy"})

    def test_expired_jobs_are_swept(self):
        server._jobs["old"] = {"status": "done", "created": time.time() - 2000, "result": {"letter": "x"}}
        self.assertEqual(self.app.get("/api/job/old").status_code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=1)
