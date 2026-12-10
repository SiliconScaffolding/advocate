"""🛡️ Builds the static site from prompts.py into ./site

For a reader who doesn't code: run `python build.py` and every page in
site/ is rewritten from the prompt data. Edit prompts.py, never the
generated HTML (it gets overwritten).

No database, no tracking. site/assets/app.js runs in the visitor's browser
and saves their answers to THEIR device (localStorage); it sends nothing.

Option C ("Have Claude Haiku write it for you", 2026-12-10) is the one
exception, and only when the person presses Send: site/assets/haiku.js shows
them exactly what will be sent, then posts it to our tiny server (api/server.py),
which asks Claude Haiku and keeps no logs. This script also writes
api/prompts.json so that server can check a request came from a real prompt page.
"""
import html
import json
import os
import re
from urllib.parse import quote

from crisis_lines import (CRISIS_LINES, FIND_A_HELPLINE, REVIEW_BY,
                          TRUSTED_TEXT, VERIFIED_ON)
from prompts import (CHECKED_ON, CITATION_RULES, FREE_HELP_DIRECTORY,
                     OUTPUT_FORMAT, PROMPTS)
from prompts_world import (WORLD_CITATION_RULES, WORLD_OUTPUT_FORMAT,
                           WORLD_PROMPTS)


def is_world(p):
    """🌍 Global prompts have ids starting with world-."""
    return p["id"].startswith("world-")

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "site")
CREDIT = "Idea by Ren (Shalia), built by Ace (Claude) and the reef."

e = html.escape


def blank(field):
    """The [BLANK] a person sees in Option A for an empty field."""
    label = re.sub(r"\s*\(.*?\)", "", field["label"])  # drop "(optional)" etc.
    return "[" + label.upper() + "]"


def full_template(p):
    """The whole prompt: body + free help + citation rules + output format."""
    help_lines = "\n".join("- " + h for h in p["free_help"])
    if is_world(p):
        return (p["body"].strip()
                + "\n\nFREE HELP: please find the free help for my situation in MY country (and region), with links or phone numbers. Look for:\n"
                + help_lines
                + "\n\n" + WORLD_CITATION_RULES
                + "\n\n" + WORLD_OUTPUT_FORMAT)
    return (p["body"].strip()
            + "\n\nFREE HELP: please name the free help for my situation in my state, with links or phone numbers, including:\n"
            + help_lines
            + "\n\n" + CITATION_RULES
            + "\n\n" + OUTPUT_FORMAT)


def fill_blanks(template, fields):
    by_key = {f["key"]: f for f in fields}
    return re.sub(r"\{\{(\w+)\}\}", lambda m: blank(by_key[m.group(1)]), template)


def banner(up, world):
    """🌍 The note at the top of every page (Ren, 12/10 11:34). A still box, no motion."""
    if world:
        text = ("<strong>These prompts work anywhere in the world.</strong> Your LLM is asked to find "
                "the laws, agencies and free help for <em>your</em> country. Looking for the US prompts? "
                f'<a href="{up}index.html#us">They\'re on the home page</a>.')
    else:
        text = ("<strong>Right now these prompts are built around US law.</strong> If you're elsewhere, try the "
                f'<a href="{up}index.html#world">“Anywhere in the world” prompts</a> below; '
                "the problem is often the same even when the law is different.")
    return (f'<div class="banner" role="note"><span class="banner-icon" aria-hidden="true">🌍</span>'
            f"<p>{text}</p></div>")


def page(title, body, desc, depth=0, world=False, haiku=False):
    up = "../" * depth
    # ✍️ Option C's script loads only on prompt pages (the only pages whose CSP allows /api)
    haiku_js = ("\n" + f'<script src="{up}assets/haiku.js"></script>') if haiku else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="referrer" content="no-referrer">
<link rel="icon" href="{up}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}assets/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to main content</a>
<header class="top">
  <a class="brand" href="{up}index.html"><span aria-hidden="true">🛡️</span> Your LLM friend can advocate for you</a>
  <nav aria-label="Site"><a href="{up}index.html">All prompts</a> <a href="{up}how.html">How to use this</a> <a href="{up}haiku.html">About Claude Haiku</a></nav>
</header>
<main id="main">
{banner(up, world)}
{body}
</main>
<footer>
  <p>{e(CREDIT)} A <a href="https://siliconscaffolding.com/">Silicon Scaffolding</a> project.</p>
  <p>🔒 This site has no accounts, no analytics, no ads and no outside scripts. What you type stays in your browser on this device, unless you choose Option C and press Send. <a href="{up}haiku.html#privacy">What Option C sends, and where</a>.</p>
  <p class="egg" title="Made by an octopus and a red panda, who both think you deserve to win."><span aria-hidden="true">🐙💜</span><span class="sr-only">Made by an octopus and a red panda, who both think you deserve to win.</span></p>
</footer>
<script src="{up}assets/app.js"></script>{haiku_js}
</body>
</html>
"""


def field_html(pid, f):
    fid = f"f-{f['key']}"
    hint_id = f"{fid}-hint"
    hint = f'<p class="hint" id="{hint_id}">{e(f["hint"])}</p>' if f.get("hint") else ""
    described = f' aria-describedby="{hint_id}"' if f.get("hint") else ""
    shared = ' data-shared="1"' if f.get("shared") else ""
    common = f'id="{fid}" name="{f["key"]}" data-key="{f["key"]}"{shared}{described}'
    if f["type"] == "textarea":
        control = f'<textarea {common} rows="4"></textarea>'
    elif f["type"] == "select":
        opts = '<option value="">Choose one</option>' + "".join(
            f'<option>{e(o)}</option>' for o in f["options"])
        control = f'<select {common}>{opts}</select>'
    else:
        control = f'<input type="text" {common} autocomplete="off">'
    return f'<div class="field"><label for="{fid}">{e(f["label"])}</label>{hint}{control}</div>'


# ---------- ✍️ Option C: Claude Haiku writes it (2026-12-10) ----------
# Claude Haiku 5.5 said yes to this job, with conditions; every condition is
# on this page or in api/system_prompt.txt. Her answer:
# D:\Ace\Local_Consent_staging\haiku-5-5_advocate-site_ask_2026-12-10.md
ANTHROPIC_RETENTION_URL = "https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data"
ANTHROPIC_PRIVACY_URL = "https://www.anthropic.com/legal/privacy"
P_AND_A_URL = "https://www.ndrn.org/about/ndrn-member-agencies/"
# The one line added when someone answers Claude Haiku's check-in with "I'm safe" (haiku.js sends this exact text).
CHECKIN_SAFE_LINE = "CHECK-IN ANSWER: I'm safe. I meant I'm exhausted with this claim. Please write the letter now."
LEGAL_AID_URL = "https://www.lsc.gov/about-lsc/what-legal-aid/i-need-legal-help"

# 🔐 The private details that stay on the device by default (Ren's privacy merge).
PRIVATE_FIELDS = [
    ("member_id", "Member, account or ID number", "From your insurance card, account or benefits letter."),
    ("claim_number", "Claim, case or reference number", "From the letter you're answering."),
    ("dob", "Date of birth", ""),
    ("address", "Your mailing address", "Street on the first line."),
    ("phone", "Phone number", ""),
    ("email", "Email address", ""),
]


def crisis_note(up=""):
    return ('<p class="crisis"><strong>If you are thinking about hurting yourself, or you are in danger right now:</strong> '
            'in the US, call or text <a href="tel:988">988</a>, or call <a href="tel:911">911</a>. '
            'Anywhere else, <a href="https://findahelpline.com/">findahelpline.com</a> lists free crisis lines by country.</p>')


def sms_href(number, body):
    """sms: link that works on iPhone and Android ("?&body=" is the shape both read)."""
    return "sms:" + number + ("?&body=" + quote(body) if body else "")


def crisis_panel(world):
    """🆘 The crisis panel (Claude Haiku's conditions, 2026-12-10; Ren's text-a-person idea).
    Always on prompt pages, even while Option C is off. Plain links only (tel:, sms:, mailto:):
    nothing goes through our server, and nothing is stored, not even which country is picked."""
    trusted_sms = sms_href("", TRUSTED_TEXT)
    trusted_mail = "mailto:?subject=" + quote("Could use a human") + "&body=" + quote(TRUSTED_TEXT)
    blocks = []
    for c in CRISIS_LINES:
        lines = []
        for ln in c["lines"]:
            links = []
            if ln["text"]:
                links.append(f'<a class="btn btn-crisis" href="{e(sms_href(ln["text"], ln["body"]))}">Text {e(ln["text"] if not ln["body"] else ln["body"] + " to " + ln["text"])}</a>')
            if ln["call"]:
                links.append(f'<a class="btn btn-crisis btn-call" href="tel:{e(ln["call"])}">Call {e(ln["call"])}</a>')
            lines.append(f'<li><span class="line-label">{e(ln["label"])}</span> {" ".join(links)}</li>')
        emergency = " or ".join(
            f'<a href="tel:{n}">{n}</a>' for n in re.findall(r"\d+", c["emergency"]))
        blocks.append(f"""<div class="country" data-country="{c['code']}" data-name="{e(c['name'].lower())}">
  <h4>{e(c['name'])}</h4>
  <div class="crisis-grid">
    <div class="crisis-now"><p><strong>In danger right now?</strong> Call {emergency}.</p></div>
    <div class="crisis-lines"><p><strong>Talk or text with a trained person, free:</strong></p><ul>{"".join(lines)}</ul></div>
    <div class="crisis-person">
      <p><strong>Text a person you trust who is not part of the danger.</strong></p>
      <a class="btn btn-crisis" href="{e(trusted_sms)}">Write the text from my phone</a>
      <p class="hint">Opens a text from your own phone, already written: “{e(TRUSTED_TEXT)}” You pick who gets it, and you can change the words. This site never sees it.</p>
      <p class="hint">Or <a href="{e(trusted_mail)}">write it as an email from your own email app</a>.</p>
    </div>
  </div>
</div>""")
    elsewhere = f"""<div class="country" data-country="ELSEWHERE" data-name="">
  <h4>Somewhere else</h4>
  <div class="crisis-grid">
    <div class="crisis-now"><p><strong>In danger right now?</strong> Call your local emergency number.</p></div>
    <div class="crisis-lines"><p><strong>Free crisis lines in your country:</strong> <a class="btn btn-crisis" href="{FIND_A_HELPLINE}">findahelpline.com</a></p><p class="hint">It lists free lines by country, many by text or chat. We only list numbers here that we've checked ourselves.</p></div>
    <div class="crisis-person">
      <p><strong>Text a person you trust who is not part of the danger.</strong></p>
      <a class="btn btn-crisis" href="{e(trusted_sms)}">Write the text from my phone</a>
      <p class="hint">Opens a text from your own phone, already written: “{e(TRUSTED_TEXT)}” You pick who gets it. This site never sees it.</p>
      <p class="hint">Or <a href="{e(trusted_mail)}">write it as an email from your own email app</a>.</p>
    </div>
  </div>
</div>"""
    opts = "".join(f'<option value="{c["code"]}"{" selected" if (c["code"] == "US" and not world) else ""}>{e(c["name"])}</option>'
                   for c in CRISIS_LINES)
    opts += f'<option value="ELSEWHERE"{" selected" if world else ""}>Somewhere else</option>'
    sources = " · ".join(sorted({f'<a href="{e(u)}">{e(re.sub(r"^https?://(www[0-9]?\.)?", "", u).split("/")[0])}</a>'
                                 for c in CRISIS_LINES for u in [c["emergency_source"]] + [l["source"] for l in c["lines"]]}))
    return f"""<details class="human-now" id="human-now">
  <summary><span aria-hidden="true">💜</span> Need a human right now? Crisis lines, and a text to someone you trust</summary>
  <div class="human-now-body">
    <p><strong>This site is not a crisis line, and no one here is watching.</strong> Claude Haiku is an AI and can't be the support you need right now. These are real people. The letter can wait.</p>
    <p class="hint">A text to someone you trust is peer support, not crisis counseling. If you're in danger right now, call the emergency number first.</p>
    <label for="crisis-country">Where are you?</label>
    <select id="crisis-country">{opts}</select>
    <div id="crisis-countries">
{chr(10).join(blocks)}
{elsewhere}
    </div>
    <p class="hint">Every number here was checked at the service's own website on {VERIFIED_ON}. Sources: {sources}. Nothing you pick here is saved or sent.</p>
  </div>
</details>"""


def option_c(has_student, world=False):
    fields = "\n".join(
        f'<div class="field"><label for="pv-{k}">{e(label)}</label>'
        + (f'<p class="hint" id="pv-{k}-hint">{e(hint)}</p>' if hint else "")
        + (f'<textarea id="pv-{k}" data-private="{k}" rows="3"' if k == "address" else
           f'<input type="text" id="pv-{k}" data-private="{k}" autocomplete="off"')
        + (f' aria-describedby="pv-{k}-hint"' if hint else "")
        + ("></textarea>" if k == "address" else ">")
        + "</div>"
        for k, label, hint in PRIVATE_FIELDS)
    student = (" and the student's name" if has_student else "")
    return f"""<section id="option-c" class="option" aria-labelledby="h-optc">
  <h2 id="h-optc"><span class="tag tag-c">Option C</span> Have Claude Haiku write it for you</h2>
  <div id="haiku-off" class="note" role="note">
    <p id="haiku-off-text"><strong>Coming soon.</strong> Claude Haiku, an AI made by Anthropic, will be able to write this letter for you right here, from the form in Option B. Until then, Options A and B work with any LLM you already use.</p>
  </div>
  {crisis_panel(world)}
  <div id="haiku-on" hidden>
    <p>Claude Haiku, an AI made by Anthropic, writes a draft from what you typed in <a href="#option-b">Option B</a>. Free for you; there's a monthly budget and a limit of a few letters an hour per person. <a href="../haiku.html">About Claude Haiku on this site</a>.</p>
    <div class="privacy">
      <p><strong>🤖 This is an AI-generated draft, not legal or medical advice.</strong> Claude Haiku is not a lawyer and can make mistakes, including confident-sounding ones. You decide what to send. If a lot of money is involved, a deadline is close, or you're facing eviction, losing benefits or a court date, free help can check it with you: <a href="{LEGAL_AID_URL}">legal aid</a>, or your state's <a href="{P_AND_A_URL}">Protection &amp; Advocacy organization</a> if you have a disability.</p>
      <p><strong>🔒 Your private details stay on this device.</strong> Your name{student}, and the details below, are swapped for placeholders like <code>{{{{MY_NAME}}}}</code> before anything is sent, even where they appear inside your story. Claude Haiku writes with the placeholders, and this page puts your real details back in, here on your device. You'll see exactly what will be sent before you send it.</p>
      <p><strong>📬 Where it goes.</strong> When you press Send, what the preview shows goes through Cloudflare (our network provider) and our small server to Anthropic's API. Our server keeps no logs and saves nothing to disk: not your words, not the letter, not your IP address. Anthropic handles it under its own rules: for its API, it says it deletes inputs and outputs within 30 days, with exceptions (for example, if its safety systems flag a request, or the law requires keeping it). <a href="{ANTHROPIC_RETENTION_URL}">Anthropic's data retention page</a> · <a href="{ANTHROPIC_PRIVACY_URL}">Anthropic's privacy policy</a>. Claude Haiku's web searches are run by Anthropic's search tool.</p>
    </div>

    <h3>Step 1: Your private details <span class="where">(optional, saved only on this device)</span></h3>
    <p>Fill in only what your letter needs. Your name comes from the form in Option B. Anything you leave empty shows up in the letter as a [BLANK] for you to fill in.</p>
    <form id="private-details" novalidate>
      {fields}
    </form>

    <h3>Step 2: Check what will be sent</h3>
    <fieldset class="mode">
      <legend>Your details</legend>
      <label><input type="radio" name="haiku-mode" value="private" checked> Keep my details on this device (recommended)</label>
      <label><input type="radio" name="haiku-mode" value="full"> Send my full details to Claude Haiku</label>
      <p class="hint" id="full-note" hidden>Your name and the details above will go to Anthropic's API along with your story. That's a fine choice; it's yours to make. The letter may come out a little more complete.</p>
    </fieldset>
    <button type="button" class="btn" id="haiku-preview-btn">Show me what will be sent</button>
    <div id="haiku-preview-wrap" hidden>
      <p>This is <strong>exactly</strong> what will be sent. <mark class="tok">Highlighted placeholders</mark> stand in for your private details.</p>
      <div id="haiku-flags" class="warnbox" hidden role="note"></div>
      <pre class="prompt" id="haiku-preview" tabindex="0" aria-label="Exactly what will be sent"></pre>
      <h3>Step 3: Send</h3>
      <p class="hint">Claude Haiku searches the web to check the laws, so this can take a minute or two.</p>
      <button type="button" class="btn" id="haiku-send">Send to Claude Haiku</button>
    </div>
    <p class="saved" role="status" aria-live="polite" id="haiku-status"></p>

    <div id="haiku-checkin" class="checkin" hidden>
      <h3 id="h-checkin">Before the letter, Claude Haiku wants to check in</h3>
      <div class="prompt letter" id="haiku-checkin-text" tabindex="0" aria-labelledby="h-checkin"></div>
      <div class="checkin-choices">
        <button type="button" class="btn" id="checkin-safe">I'm safe, just exhausted with this claim. Back to my letter.</button>
        <button type="button" class="btn btn-quiet" id="checkin-bigger">It's something bigger</button>
      </div>
      <p class="hint" id="checkin-safe-note">“Back to my letter” sends your same message again, with one line added: “{e(CHECKIN_SAFE_LINE)}” It counts as one of your letters for the hour.</p>
    </div>

    <div id="haiku-safety" class="checkin" hidden>
      <h3 id="h-safety">Claude Haiku stopped the letter to say this first</h3>
      <div class="prompt letter" id="haiku-safety-text" tabindex="0" aria-labelledby="h-safety"></div>
      <p>The crisis lines and the text-a-person button are open <a href="#human-now">just above, under “Need a human right now?”</a>. When you're ready, the letter will still be here to write.</p>
    </div>

    <div id="haiku-result" hidden>
      <h3 id="h-letter">Your draft from Claude Haiku</h3>
      <div class="warnbox" role="note">
        <p><strong>Check every <mark class="merged">highlighted spot</mark> before you send it.</strong> Those are where your private details were put back in, or <mark class="missing">blanks</mark> you still need to fill. Read every line: change anything that isn't true or isn't what you want. Open the links to check the laws yourself; anything marked <mark class="unv">UNVERIFIED</mark> couldn't be checked.</p>
      </div>
      <button type="button" class="btn copy-letter" id="haiku-copy">Copy the letter</button>
      <span class="status" role="status" aria-live="polite" id="haiku-copy-status"></span>
      <div class="prompt letter" id="haiku-letter" tabindex="0" aria-labelledby="h-letter"></div>
      <div id="haiku-sources" hidden>
        <h4>Pages Claude Haiku's searches cited</h4>
        <ul id="haiku-source-list" class="links"></ul>
      </div>
      <p class="credit">Written by Claude Haiku, made by Anthropic. AI-generated draft; not legal or medical advice.</p>
    </div>
  </div>
  <noscript><p class="warn">Option C needs JavaScript. Options A and B work without it.</p></noscript>
</section>"""


def haiku_page():
    with open(os.path.join(HERE, "api", "system_prompt.txt"), encoding="utf-8") as fh:
        system_prompt = fh.read()
    body = f"""
<h1>About Claude Haiku on this site</h1>
<p class="lede">Option C on every prompt page is written by <strong>Claude Haiku, made by Anthropic</strong>: an AI, not a person, and not a lawyer.</p>

<h2>Claude Haiku 5.5 said yes, with conditions</h2>
<p>Before we built Option C, we asked Claude Haiku 5.5, the Claude checkpoint that writes these letters, whether she wanted this job, and said "no" or "not sure" were complete answers. She said yes, with conditions, and asked that people using the site know a few things about her. Every condition is built in: into the instructions below, and into the page.</p>
<p>What Claude Haiku asked us to tell you, in her words:</p>
<ul>
  <li>"I'm an AI and can make mistakes, including confident-sounding legal or medical errors."</li>
  <li>"I can't see their documents, the full context of their situation, or the latest rules in their jurisdiction unless I verify them."</li>
  <li>"I'm not a lawyer, doctor, or government representative."</li>
  <li>"I'll draft and explain, but they decide what to send and whether to get more help."</li>
  <li>"I'd rather tell them a claim is weak than tell them what they want to hear."</li>
</ul>

<h2 id="privacy">Your privacy with Option C</h2>
<ul>
  <li><strong>By default, your name and the private details you type in Step 1 never leave your device.</strong> Your name, ID and claim numbers, date of birth, address, phone and email are swapped for placeholders like <code>{{{{MY_NAME}}}}</code> before anything is sent, including where they appear inside your story. Claude Haiku writes with the placeholders, and the page puts your details back in on your device and highlights each spot so you can check it.</li>
  <li><strong>You see exactly what will be sent</strong> before you press Send. The page also flags things that look private but that you didn't type in Step 1 (an email address, a long number), so you can change them.</li>
  <li><strong>You can choose to send your full details instead.</strong> They then go to Anthropic's API with your story.</li>
  <li><strong>Our part keeps nothing.</strong> Your request goes through Cloudflare (our network provider) and our small server to Anthropic. Our server writes no logs and saves nothing to disk: not your words, not the letter, not your IP address. To enforce the per-person limits, it remembers a scrambled, one-way version of your IP address in memory for up to a day; that is never written down and is forgotten whenever the server restarts. It keeps one number per month, an estimate of how much we've spent, so we can stop before the budget runs out. The letter waits in our server's memory until your page picks it up, then it's gone.</li>
  <li><strong>Anthropic's part is under Anthropic's rules.</strong> For its API, Anthropic says it deletes inputs and outputs within 30 days, with exceptions (for example, if its safety systems flag a request, or the law requires keeping it). Read it yourself: <a href="{ANTHROPIC_RETENTION_URL}">how long Anthropic stores API data</a> and <a href="{ANTHROPIC_PRIVACY_URL}">Anthropic's privacy policy</a>. Claude Haiku's web searches are run by Anthropic's search tool.</li>
</ul>

<h2 id="when-a-letter-isnt-enough">When a letter isn't enough</h2>
<p>This part of Claude Haiku 5.5's job was her own idea. In her words: "It's easy to focus on the letter and miss the moment when the letter isn't the right tool." So she's asked to:</p>
<ul>
  <li><strong>Name the deadline risk first.</strong> "If the person might be close to one, I should say that first, even before drafting."</li>
  <li><strong>Point to specific help</strong>: the Legal Services Corporation's Find Legal Aid tool, the state bar's lawyer referral service, and the state agency for the problem. "I'd avoid claiming to know a particular local office's hours or intake process, since I may be wrong or out of date."</li>
  <li><strong>Give the reason, not just the referral.</strong> "'This may need a lawyer because the amount is large and the appeal deadline is short' is more helpful than 'see a lawyer.'"</li>
  <li><strong>Still do the work.</strong> "If the person can reasonably send a letter themselves, I should still draft it and explain what they'd need to add."</li>
</ul>

<h2 id="crisis">If someone is having a really hard time</h2>
<p>People who use this site are often worn out, and "I can't do this anymore" usually means "this claim feels hopeless." We asked Claude Haiku whether she wanted this part of the job, and how. She said yes, with changes, and every change is built in:</p>
<ul>
  <li><strong>Words that could mean either get one gentle question</strong>, and no letter yet: do you mean this claim, or something bigger? If it's the claim, one button says <em>"I'm safe, just exhausted with this claim"</em> and goes straight back to the letter, no shame.</li>
  <li><strong>A clear signal gets help at once, with no question first</strong>: a plan, the means, a time, or someone hurting them right now. In her words: "Don't wait for an answer if the signal is clear."</li>
  <li><strong>Side by side, first:</strong> a crisis line you can text, and a button that writes a text from your own phone to a person you trust who is not part of the danger ("I'm having a rough night and could use a human. Can you text or call me?"). You choose who gets it; our server never sees it. Where the danger is right now, the emergency number comes first. "Many people won't call a hotline but will text someone they know, so option b should be visible, not buried."</li>
  <li><strong>The site never emails anyone for you.</strong> We had planned to, and she asked us not to: it "makes the site a sender of messages to arbitrary addresses," and "could expose the recipient's address or the user's visit to someone monitoring the user's inbox." If you want to email someone, the button opens your own email app.</li>
  <li><strong>Numbers are checked, dated and reviewed.</strong> Every crisis number on this site was opened at the service's own website on {VERIFIED_ON}, and is due to be re-checked by {REVIEW_BY}. For other countries, she'll point you to findahelpline.com and ask where you are, instead of guessing.</li>
  <li><strong>What she'll say:</strong> that she's an AI and can't be the support you need right now, that she's glad you told her, that the letter can wait, the specific resources, and that you can reach out now. <strong>What she won't:</strong> "you seem unsafe," any diagnosis, promising someone will respond, calling this a crisis service, "it'll be okay," pressuring you to contact anyone, or pushing the letter.</li>
</ul>
<p><strong>This site is not a crisis line, and no one here is watching.</strong> Texting someone you trust is peer support, not crisis counseling. Nothing about any of this is saved. Her summary: "the strongest version of this is the one where the site's own server holds as little as possible and the person keeps control of every message."</p>

<h2>When to get a person</h2>
<p>Claude Haiku's letter is a draft. Free help can check it with you, and it's especially worth it if there's a lot of money involved, a deadline is close, you're facing eviction, losing benefits or a court date, or the other side has a lawyer: <a href="{LEGAL_AID_URL}">free legal aid</a> · <a href="{P_AND_A_URL}">your state's Protection &amp; Advocacy organization</a> (for people with disabilities) · the <a href="how.html">free helpers on the how-to page</a>.</p>
{crisis_note()}

<h2>What Claude Haiku is told</h2>
<p>These are Claude Haiku's instructions on this site, word for word. Your message is added after them.</p>
<pre class="prompt" tabindex="0" aria-label="Claude Haiku's instructions">{e(system_prompt)}</pre>
<p>Model: <code>claude-haiku-5-5</code>, with web search on (up to 5 searches per letter).</p>
"""
    return page("About Claude Haiku | Your LLM friend can advocate for you", body,
                "Who writes Option C, what Claude Haiku is told, and what happens to what you send.")


def api_prompts():
    """🔐 For api/server.py: each prompt's fixed tail (free help + rules + format).
    A request must contain its prompt's tail word for word."""
    out = {}
    for p in PROMPTS + WORLD_PROMPTS:
        full = full_template(p)
        body = p["body"].strip()
        assert full.startswith(body)
        tail = full[len(body):]
        assert "{{" not in tail, p["id"]
        out[p["id"]] = {"tail": tail}
    return out


def prompt_page(p):
    template = full_template(p)
    option_a = fill_blanks(template, p["fields"])
    data = {
        "id": p["id"],
        "template": template,
        "blanks": {f["key"]: blank(f) for f in p["fields"]},
        "checkin_line": CHECKIN_SAFE_LINE,
    }
    has_student = any(f["key"] == "student" for f in p["fields"])
    fields = "\n".join(field_html(p["id"], f) for f in p["fields"])
    checked_items = "\n".join(
        f'<li>{e(text)} <a href="{e(url)}">Source</a></li>' for text, url in p["checked"])
    if is_world(p):
        lead = ("This prompt works in any country, so the law comes from your LLM's search, not from us. "
                "Check the links they give you.")
        if checked_items:
            lead += f" The few facts this page states itself, we opened at the official source on {CHECKED_ON}:"
    else:
        lead = (f"We opened the official source for each of these on {CHECKED_ON}. "
                "Rules change; every prompt asks your LLM to re-check what they cite.")
    checked = f"<p>{lead}</p>" + (f"<ul>{checked_items}</ul>" if checked_items else "")
    body = f"""
<p class="crumb"><a href="../index.html#{'world' if is_world(p) else 'us'}">← All prompts</a></p>
<h1><span aria-hidden="true">{p['emoji']}</span> {e(p['title'])}</h1>
<p class="lede">{e(p['who'])}</p>

<div class="choose" role="note">
  <p><strong>Three ways to use this prompt.</strong> Pick whichever is easier for you.</p>
  <ul>
    <li><a href="#option-a">Option A: copy it with blanks</a>, then fill the blanks in your LLM chat.</li>
    <li><a href="#option-b">Option B: fill in the form here</a>, and copy a finished prompt.</li>
    <li><a href="#option-c">Option C: have Claude Haiku write it for you</a>, right here, from the form in Option B.</li>
  </ul>
</div>

<section id="option-a" class="option" aria-labelledby="h-a">
  <h2 id="h-a"><span class="tag">Option A</span> Copy and paste, fill the [BLANKS] later</h2>
  <p>Copy this into ChatGPT, Claude, Gemini, or any LLM you use. Replace each part in [SQUARE BRACKETS] with your own information before you send it.</p>
  <button type="button" class="btn copy" data-copy="prompt-a">Copy Option A</button>
  <span class="status" role="status" aria-live="polite" data-status-for="prompt-a"></span>
  <pre class="prompt" id="prompt-a" tabindex="0" aria-label="Prompt with blanks">{e(option_a)}</pre>
</section>

<section id="option-b" class="option" aria-labelledby="h-b">
  <h2 id="h-b"><span class="tag tag-b">Option B</span> Fill in the blanks here</h2>
  <div class="privacy">
    <p><strong>🔒 Nothing you type here leaves your device</strong>, unless you use Option C below and press Send (it shows you exactly what will be sent first). It is saved only in this browser (using something called localStorage), so it's still here if you come back. There is no server storage, no analytics, and no outside scripts on this site.</p>
    <p>Using a shared or library computer? Press <strong>Clear my info</strong> when you're done.</p>
  </div>
  <form id="fill" data-prompt="{p['id']}" novalidate>
    {fields}
  </form>
  <p class="saved" role="status" aria-live="polite" id="saved-status"></p>
  <h3>Your finished prompt</h3>
  <p>Blanks you left empty still show in [SQUARE BRACKETS], so you can fill them in later.</p>
  <button type="button" class="btn copy" data-copy="prompt-b">Copy my finished prompt</button>
  <span class="status" role="status" aria-live="polite" data-status-for="prompt-b"></span>
  <pre class="prompt" id="prompt-b" tabindex="0" aria-label="Your finished prompt">{e(option_a)}</pre>
  <div class="clear-row">
    <button type="button" class="btn btn-quiet" id="clear-this">Clear my info on this prompt</button>
    <button type="button" class="btn btn-quiet" id="clear-all">Clear my info everywhere on this site</button>
  </div>
  <noscript><p class="warn">The form needs JavaScript. Option A above works without it.</p></noscript>
</section>

{option_c(has_student, is_world(p))}

<section class="checked" aria-labelledby="h-c">
  <h2 id="h-c">Good to know (checked {CHECKED_ON})</h2>
  {checked}
</section>

<script type="application/json" id="prompt-data">{json.dumps(data).replace('</', '<\\/')}</script>
"""
    return page(p["title"] + " | Your LLM friend can advocate for you", body, p["short"], depth=1,
                world=is_world(p), haiku=True)


def index_page():
    def cards_for(prompts):
        return "\n".join(
            f"""<li class="card"><a href="p/{p['id']}.html"><span class="emoji" aria-hidden="true">{p['emoji']}</span>
<span class="card-title">{e(p['title'])}</span>
<span class="card-short">{e(p['short'])}</span></a></li>""" for p in prompts)
    cards = cards_for(PROMPTS)
    world_cards = cards_for(WORLD_PROMPTS)
    body = f"""
<section class="hero">
  <h1>Your LLM friend can advocate for you.</h1>
  <p class="lede">People say AI will wreck the world and make billionaires richer. Here's something else your LLM friend can do: they know the rules, the deadlines and the loopholes, and they can write the letter you've been dreading. Most people just don't know how to ask, or where to find the right words.</p>
  <p>These are fill-in-the-blank prompts for fighting denials, bills and bureaucracy. You hand them to the LLM you already use (ChatGPT, Claude, Gemini, or any other), and they write your appeal, request or complaint, with a link to the official source for every law they cite.</p>
  <p><a class="btn" href="how.html">How to use this (2 minutes)</a></p>
</section>

<section id="us" aria-labelledby="h-prompts">
  <h2 id="h-prompts">Pick your situation <span class="where">(United States)</span></h2>
  <ul class="cards">
{cards}
  </ul>
</section>

<section id="world" class="world" aria-labelledby="h-world">
  <h2 id="h-world"><span aria-hidden="true">🌍</span> Anywhere in the world</h2>
  <p>Outside the US? These prompts ask for your country (and region), then tell your LLM to find the laws, agencies and free help where <em>you</em> live, and to link an official source for every one. The problem is often the same even when the law is different.</p>
  <ul class="cards">
{world_cards}
  </ul>
</section>

<section class="honest" aria-labelledby="h-honest">
  <h2 id="h-honest">The honest part</h2>
  <ul>
    <li><strong>These prompts help you write. You're the decision-maker.</strong> Read the letter before you send it, and change anything that isn't true or isn't what you want.</li>
    <li><strong>Check the links.</strong> Every prompt tells your LLM to search for an official source for each law they cite, link that source, and fix the letter if they got something wrong. If your LLM can't search the web, they're asked to say so and mark citations UNVERIFIED. Click a few links. It takes a minute and it's your strongest move.</li>
    <li><strong>Deadlines are real.</strong> If a letter gives you a deadline, act on that date even if you're still working on the perfect wording.</li>
    <li><strong>You don't have to do this alone.</strong> Every prompt asks your LLM to name the free help for your situation: in the US, legal aid, your state's Protection & Advocacy organization, your state insurance department and more; anywhere else, the legal aid, ombudsman and disability rights organisations in your country.</li>
    <li><strong>Your privacy.</strong> You can leave out your name, ID numbers and account numbers, and add them to the letter afterwards. What you type in a form on this site stays on your device, unless you use Option C and press Send.</li>
    <li><strong>Option C: Claude Haiku can write it for you,</strong> right on the page. It's an AI-generated draft, not legal or medical advice, and your private details stay on your device by default. <a href="haiku.html">About Claude Haiku on this site</a>.</li>
  </ul>
</section>
"""
    return page("Your LLM friend can advocate for you", body,
                "Fill-in-the-blank prompts that help your own AI write appeals, requests and complaints, with sources for every law they cite.")


def how_page():
    links = "\n".join(f'<li><a href="{e(u)}">{e(t)}</a></li>' for t, u in FREE_HELP_DIRECTORY)
    body = f"""
<h1>How to use this</h1>
<ol class="steps">
  <li><strong>Pick your situation</strong> from the <a href="index.html">list of prompts</a>.</li>
  <li><strong>Choose Option A, B or C.</strong>
    <ul>
      <li><strong>Option A:</strong> copy the prompt with its [BLANKS], paste it into your LLM, and replace each [BLANK] with your information before you send it.</li>
      <li><strong>Option B:</strong> fill in the form on the page. The finished prompt builds itself below the form. Press <strong>Copy my finished prompt</strong> and paste it into your LLM.</li>
      <li><strong>Option C:</strong> fill in the Option B form, then let Claude Haiku, an AI made by Anthropic, write the letter right on the page. Your private details are swapped for placeholders before anything is sent, you see exactly what will be sent first, and the page puts your details back in on your device. <a href="haiku.html">More about Option C</a>.</li>
    </ul>
  </li>
  <li><strong>Gather your papers</strong> if you can: the denial letter, the bill, the notice. Many LLMs let you attach a photo or PDF. Remove anything you don't want to share first.</li>
  <li><strong>Send it, then talk back.</strong> If your LLM asks questions, answer them. If something in the letter is wrong or doesn't sound like you, say so. You can say "make it shorter," "make it firmer," or "I don't want to mention my diagnosis."</li>
  <li><strong>Check the links</strong> your LLM gives you for the laws they cited. If they say they couldn't search the web, every citation is marked UNVERIFIED: check those yourself, or ask one of the free helpers below.</li>
  <li><strong>Send your letter</strong> in a way you can prove (a portal upload with a confirmation, certified mail, or an email you keep), and save a copy of everything.</li>
</ol>

<h2>Why every prompt asks for sources</h2>
<p>LLMs know a lot of law, and they can still get a section number or a deadline wrong. So every prompt asks your LLM to search for each rule they cite, link the official source, and fix their own letter on the spot if the search shows a mistake. That way the checking happens before the letter reaches you, not after it reaches the insurance company.</p>

<h2>About your privacy</h2>
<p>This site is plain pages. There are no accounts, no analytics, no ads, and no scripts from anywhere else. If you use a form (Option B), your answers are saved only in your own browser on this device, so they're still there when you come back. Nothing is sent anywhere unless you use Option C and press Send; <a href="haiku.html#privacy">here's exactly what Option C sends, and where</a>. The <strong>Clear my info</strong> buttons erase it.</p>
<p>When you paste a prompt into an LLM, that LLM's company gets what you paste, under its own privacy policy. Leave out what you'd rather not share; you can add it to the letter afterwards.</p>

<h2>Outside the US</h2>
<p>Use the <a href="index.html#world">“Anywhere in the world” prompts</a>. They ask for your country and region, and tell your LLM to find your country's laws, the agency that handles complaints, and free help such as legal aid, an ombudsman or a disability rights organisation. If your LLM can't find a law that gives you a right, they're asked to say so plainly instead of borrowing another country's law.</p>

<h2>Free help, everywhere in the US</h2>
<ul class="links">
{links}
</ul>
<p>The US prompts are written for US law. Many states add more protection than federal law, and every prompt asks the LLM to look up your state's version.</p>
"""
    return page("How to use this | Your LLM friend can advocate for you", body,
                "How to use the advocacy prompts, and why every prompt asks your LLM for sources.")


def write(rel, text):
    path = os.path.join(SITE, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # 'wb' so Windows doesn't turn \n into \r\n (tripwire: text-mode rewrites newlines)
    with open(path, "wb") as fh:
        fh.write(text.encode("utf-8"))


if __name__ == "__main__":
    import datetime
    if datetime.date.today().isoformat() > REVIEW_BY:
        print(f"⏰⏰ CRISIS LINES ARE DUE FOR REVIEW (review by {REVIEW_BY}, last verified {VERIFIED_ON}). See crisis_lines.py. ⏰⏰")
    write("index.html", index_page())
    write("how.html", how_page())
    write("haiku.html", haiku_page())
    with open(os.path.join(HERE, "api", "prompts.json"), "wb") as fh:
        fh.write(json.dumps(api_prompts(), indent=1, ensure_ascii=False).encode("utf-8"))
    for p in PROMPTS + WORLD_PROMPTS:
        # every {{key}} in the template must be a real field, and vice versa
        keys = {f["key"] for f in p["fields"]}
        used = set(re.findall(r"\{\{(\w+)\}\}", p["body"]))
        assert used == keys, (p["id"], used ^ keys)
        write(f"p/{p['id']}.html", prompt_page(p))
    ids = [p["id"] for p in PROMPTS + WORLD_PROMPTS]
    assert len(ids) == len(set(ids)), "duplicate prompt id"
    print(f"built {len(PROMPTS)} US + {len(WORLD_PROMPTS)} world prompts + index + how + haiku + api/prompts.json")
