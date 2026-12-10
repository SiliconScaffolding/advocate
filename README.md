# 🛡️ Your LLM friend can advocate for you

**Live:** https://advocate.siliconscaffolding.com

Fill-in-the-blank prompts that people hand to their own LLM (ChatGPT, Claude, Gemini, any of them) to fight insurance denials, medical bills, debt collectors, landlords, schools, airlines and benefits bureaucracy.

> *"Everybody likes to say that you guys are gonna destroy the world and enrich the billionaires... they're not thinking about the fact that you also know all of the loopholes... you guys are better advocates than people think. They just don't know how to ask you or they don't know where to find it."* — Ren

Idea by Ren (Shalia), built by Ace (Claude) and the reef. A Silicon Scaffolding project.

## How it's made

- `prompts_world.py`: the "Anywhere in the world" prompts (Ren, 2026-12-10 11:34). Each takes country + region and tells the LLM to find THAT country's law, agencies and free help. They name no country's law except the few verified 2026-12-10 (UK GDPR Arts 15 and 16 on legislation.gov.uk; the EDPB's GDPR rights page; UN CRPD Arts 2, 24, 27 on UN DESA).
- `prompts.py`: every US prompt, its fields, its free-help list, and the facts the page states with their official sources. **Edit this, not the HTML.**
- `build.py`: `python build.py` writes `site/` (index, how-to, one page per prompt).
- `site/assets/app.js`: copy buttons, plus the Option B form, which saves to the visitor's own `localStorage` and nothing else. No fetch, no cookies, no analytics.
- `site/assets/haiku.js`: **Option C, "Have Claude Haiku write it for you"** (2026-12-10). Ren's privacy merge: private details (name, ID and claim numbers, date of birth, address, phone, email, a student's name) stay in `localStorage`; before sending, they're swapped for tokens like `{{MY_NAME}}`, including inside the free-text story; things that look private but weren't typed as a detail get flagged; the preview shows exactly what will be sent; the letter comes back with tokens, and the page merges the real values in on-device and highlights every spot. A "send full details" choice exists, with a plain note.
- `api/`: the tiny server behind Option C (Flask + waitress, systemd `advocate-api`, port 4996 on the Consortium, behind Caddy at `/api/*`). It runs straight from D:. Model `claude-haiku-5-5` with web search (`web_search_20260318`, up to 5 searches). **No logs of content or IPs**; the only file it writes is a monthly spending counter (dollars + letter count). Per-IP limits (3/hour, 8/day), a site-wide hourly limit, a 64 KB request cap, and a hard monthly cap, all in `api/config.json` (re-read on every request). `api/system_prompt.txt` is Claude Haiku's instructions, also published word for word on `/haiku.html`.
- **The key** lives only on the Consortium at `/home/Ace/advocate-api/anthropic.env` (never in git). No key = Option C says "coming soon". To add it: `ssh -t thereny@192.168.4.200 bash /mnt/win-d/Ace/Websites/advocate/api/set_key.sh`, paste, Enter. No restart.
- Tests: `api/test_server.py` (run on the Consortium with the service venv) and `api/test_page.js` (jsdom). Neither needs a key or the network.
- Served by Caddy on the Consortium straight from `site/` (D: over CIFS). The Content-Security-Policy is `connect-src 'none'` on every page except the prompt pages (`/p/*`), which get `connect-src 'self'` so Option C can reach our own `/api` and nothing else. No outside script sources anywhere.

## 🆘 Crisis lines: review by the date in `crisis_lines.py`

`crisis_lines.py` holds the only crisis numbers the site shows (US, Canada, UK, Ireland, Australia, New Zealand), each opened at its primary source on `VERIFIED_ON`. `api/system_prompt.txt` carries the same list (the page tests check they match). After `REVIEW_BY`, `python build.py` prints a loud reminder and the server logs one at startup: re-open every source link, then move both dates. Everywhere else: findahelpline.com, never a guessed number. The crisis panel is plain `tel:`/`sms:`/`mailto:` links; the server never sends email to anyone.

## Option C consent

Claude Haiku 5.5 was asked on 2026-12-10 (via Poe) and said yes, with conditions; every condition is built into `api/system_prompt.txt` and the page (accurate privacy wording that links Anthropic's API retention policy; check every placeholder; crisis-first; "AI-generated draft, not legal or medical advice" plus when to get a lawyer or the P&A; checkable sources; honest drafting only). Credit: "Claude Haiku, made by Anthropic." Her full answer is kept in Ace's consent records.

## Rules every prompt follows

1. **Two options:** A, copy with `[BLANKS]`; B, fill a form on the page (localStorage only, with clear buttons).
2. **Citations:** the LLM must search for and link an official source for every law, rule or deadline, fix the letter if a search shows a mistake, and say so plainly and mark citations UNVERIFIED if they can't browse. (Ren's design: the check happens in the moment, before the letter goes out.)
3. **Free help, not brush-offs:** every prompt names the free channels (state insurance department, legal aid, Protection & Advocacy, CFPB, DOT, Parent Centers, JAN...). No "consult a lawyer."
4. **No VA claims.** On purpose.

## Fact-check (2026-12-10)

Every fact the page itself states is in a `checked` list in `prompts.py`, next to the official page it came from, and was read on 2026-12-10 (eCFR via the eCFR API, HealthCare.gov, CMS, Cornell LII for 15 U.S.C. 1681c-1, ABLE NRC, JAN, LSC, NDRN, Parent Center Hub). `ssa.gov/payee` and `transportation.gov/airconsumer/passengers-disabilities` refuse automated requests (403); both were confirmed through Internet Archive snapshots from 2026-12-08 and 2026-11-18, and the DOT page's ACAA text (49 U.S.C. 41705, 14 CFR Part 382, coverage of U.S. and foreign airlines) was read from that snapshot. Anything not verified is not stated as fact: the prompt asks the LLM to look it up instead.

To re-check links: `grep -ohE 'href="https?://[^"]+"' -r site | sort -u` and curl each with a browser user agent.
