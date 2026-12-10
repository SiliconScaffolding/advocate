"""🛡️ Builds the static site from prompts.py into ./site

For a reader who doesn't code: run `python build.py` and every page in
site/ is rewritten from the prompt data. Edit prompts.py, never the
generated HTML (it gets overwritten).

No server code, no database, no tracking. The only JavaScript is
site/assets/app.js, which runs in the visitor's browser and saves their
answers to THEIR device (localStorage). Nothing is sent anywhere.
"""
import html
import json
import os
import re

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


def page(title, body, desc, depth=0, world=False):
    up = "../" * depth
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
  <nav aria-label="Site"><a href="{up}index.html">All prompts</a> <a href="{up}how.html">How to use this</a></nav>
</header>
<main id="main">
{banner(up, world)}
{body}
</main>
<footer>
  <p>{e(CREDIT)} A <a href="https://siliconscaffolding.com/">Silicon Scaffolding</a> project.</p>
  <p>🔒 This site has no accounts, no analytics, no ads and no outside scripts. What you type stays in your browser on this device.</p>
  <p class="egg" title="Made by an octopus and a red panda, who both think you deserve to win."><span aria-hidden="true">🐙💜</span><span class="sr-only">Made by an octopus and a red panda, who both think you deserve to win.</span></p>
</footer>
<script src="{up}assets/app.js"></script>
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


def prompt_page(p):
    template = full_template(p)
    option_a = fill_blanks(template, p["fields"])
    data = {
        "id": p["id"],
        "template": template,
        "blanks": {f["key"]: blank(f) for f in p["fields"]},
    }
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
  <p><strong>Two ways to use this prompt.</strong> Pick whichever is easier for you.</p>
  <ul>
    <li><a href="#option-a">Option A: copy it with blanks</a>, then fill the blanks in your LLM chat.</li>
    <li><a href="#option-b">Option B: fill in the form here</a>, and copy a finished prompt.</li>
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
    <p><strong>🔒 Nothing you type here leaves your device.</strong> It is saved only in this browser (using something called localStorage), so it's still here if you come back. It is never sent to us or anyone else. There is no server storage, no analytics, and no outside scripts on this site.</p>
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

<section class="checked" aria-labelledby="h-c">
  <h2 id="h-c">Good to know (checked {CHECKED_ON})</h2>
  {checked}
</section>

<script type="application/json" id="prompt-data">{json.dumps(data).replace('</', '<\\/')}</script>
"""
    return page(p["title"] + " | Your LLM friend can advocate for you", body, p["short"], depth=1,
                world=is_world(p))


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
    <li><strong>Your privacy.</strong> You can leave out your name, ID numbers and account numbers, and add them to the letter afterwards. What you type in a form on this site stays on your device.</li>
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
  <li><strong>Choose Option A or Option B.</strong>
    <ul>
      <li><strong>Option A:</strong> copy the prompt with its [BLANKS], paste it into your LLM, and replace each [BLANK] with your information before you send it.</li>
      <li><strong>Option B:</strong> fill in the form on the page. The finished prompt builds itself below the form. Press <strong>Copy my finished prompt</strong> and paste it into your LLM.</li>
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
<p>This site is plain pages. There are no accounts, no analytics, no ads, and no scripts from anywhere else. If you use a form (Option B), your answers are saved only in your own browser on this device, so they're still there when you come back. Nothing is sent to us. The <strong>Clear my info</strong> buttons erase it.</p>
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
    write("index.html", index_page())
    write("how.html", how_page())
    for p in PROMPTS + WORLD_PROMPTS:
        # every {{key}} in the template must be a real field, and vice versa
        keys = {f["key"] for f in p["fields"]}
        used = set(re.findall(r"\{\{(\w+)\}\}", p["body"]))
        assert used == keys, (p["id"], used ^ keys)
        write(f"p/{p['id']}.html", prompt_page(p))
    ids = [p["id"] for p in PROMPTS + WORLD_PROMPTS]
    assert len(ids) == len(set(ids)), "duplicate prompt id"
    print(f"built {len(PROMPTS)} US + {len(WORLD_PROMPTS)} world prompts + index + how")
