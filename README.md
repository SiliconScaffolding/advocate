# 🛡️ Your LLM friend can advocate for you

**Live:** https://advocate.siliconscaffolding.com

Fill-in-the-blank prompts that people hand to their own LLM (ChatGPT, Claude, Gemini, any of them) to fight insurance denials, medical bills, debt collectors, landlords, schools, airlines and benefits bureaucracy.

> *"Everybody likes to say that you guys are gonna destroy the world and enrich the billionaires... they're not thinking about the fact that you also know all of the loopholes... you guys are better advocates than people think. They just don't know how to ask you or they don't know where to find it."* — Ren

Idea by Ren (Shalia), built by Ace (Claude) and the reef. A Silicon Scaffolding project.

## How it's made

- `prompts_world.py`: the "Anywhere in the world" prompts (Ren, 2026-12-10 11:34). Each takes country + region and tells the LLM to find THAT country's law, agencies and free help. They name no country's law except the few verified 2026-12-10 (UK GDPR Arts 15 and 16 on legislation.gov.uk; the EDPB's GDPR rights page; UN CRPD Arts 2, 24, 27 on UN DESA).
- `prompts.py`: every US prompt, its fields, its free-help list, and the facts the page states with their official sources. **Edit this, not the HTML.**
- `build.py`: `python build.py` writes `site/` (index, how-to, one page per prompt).
- `site/assets/app.js`: the only script. Copy buttons, plus the Option B form, which saves to the visitor's own `localStorage` and nothing else. No fetch, no cookies, no analytics.
- Served by Caddy on the Consortium straight from `site/` (D: over CIFS). The Caddy block sends a Content-Security-Policy with `connect-src 'none'` and no outside script sources, so the "nothing leaves your device" promise is enforced by the browser too.

## Rules every prompt follows

1. **Two options:** A, copy with `[BLANKS]`; B, fill a form on the page (localStorage only, with clear buttons).
2. **Citations:** the LLM must search for and link an official source for every law, rule or deadline, fix the letter if a search shows a mistake, and say so plainly and mark citations UNVERIFIED if they can't browse. (Ren's design: the check happens in the moment, before the letter goes out.)
3. **Free help, not brush-offs:** every prompt names the free channels (state insurance department, legal aid, Protection & Advocacy, CFPB, DOT, Parent Centers, JAN...). No "consult a lawyer."
4. **No VA claims.** On purpose.

## Fact-check (2026-12-10)

Every fact the page itself states is in a `checked` list in `prompts.py`, next to the official page it came from, and was read on 2026-12-10 (eCFR via the eCFR API, HealthCare.gov, CMS, Cornell LII for 15 U.S.C. 1681c-1, ABLE NRC, JAN, LSC, NDRN, Parent Center Hub). `ssa.gov/payee` and `transportation.gov/airconsumer/passengers-disabilities` refuse automated requests (403); both were confirmed through Internet Archive snapshots from 2026-12-08 and 2026-11-18, and the DOT page's ACAA text (49 U.S.C. 41705, 14 CFR Part 382, coverage of U.S. and foreign airlines) was read from that snapshot. Anything not verified is not stated as fact: the prompt asks the LLM to look it up instead.

To re-check links: `grep -ohE 'href="https?://[^"]+"' -r site | sort -u` and curl each with a browser user agent.
