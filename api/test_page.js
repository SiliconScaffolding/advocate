// 🧪 Tests for Option C in the browser (haiku.js), using jsdom and a fake server.
// Run:  NODE_PATH=<folder with jsdom in node_modules> node api/test_page.js
// No network: fetch() is replaced by a fake that records what would be sent.
"use strict";
const fs = require("fs");
const path = require("path");
const { JSDOM } = require("jsdom");

const SITE = path.join(__dirname, "..", "site");
const PROMPTS = JSON.parse(fs.readFileSync(path.join(__dirname, "prompts.json"), "utf8"));
let failures = 0, passes = 0;
function ok(cond, msg) { if (cond) { passes++; } else { failures++; console.log("FAIL: " + msg); } }

function wait(ms) { return new Promise((r) => setTimeout(r, ms)); }

async function load(pageFile, serverMode, store) {
  const html = fs.readFileSync(path.join(SITE, "p", pageFile), "utf8")
    .replace(/<script src="[^"]*"><\/script>/g, "");
  const dom = new JSDOM(html, { url: "https://advocate.siliconscaffolding.com/p/" + pageFile, runScripts: "outside-only" });
  const w = dom.window;
  if (store) { for (const [k, v] of Object.entries(store)) { w.localStorage.setItem(k, v); } }
  const sent = [];
  w.setTimeout = setTimeout; // keep timers real
  w.fetch = async (url, opts) => {
    sent.push({ url, opts });
    const json = (o, status = 200) => ({ status, json: async () => o });
    if (url === "/api/status") {
      if (serverMode === "down") { throw new Error("network"); }
      return json(serverMode === "on" ? { enabled: true, reason: "ok" } : { enabled: false, reason: serverMode });
    }
    if (url === "/api/write") { return serverMode.write ? json(serverMode.write, 429) : json({ job: "J1" }, 202); }
    if (url === "/api/job/J1") { return json(w.__nextLetter); }
    throw new Error("unexpected fetch " + url);
  };
  w.eval(fs.readFileSync(path.join(SITE, "assets", "app.js"), "utf8"));
  w.eval(fs.readFileSync(path.join(SITE, "assets", "haiku.js"), "utf8"));
  await wait(20);
  return { w, d: w.document, sent };
}

function type(w, el, value) {
  el.value = value;
  el.dispatchEvent(new w.Event("input", { bubbles: true }));
}

(async () => {
  // 1. Feature flag: no key / server down -> "coming soon"; key -> form shows.
  for (const mode of ["no_key", "down", "off"]) {
    const { d } = await load("insurance-denial.html", mode);
    ok(!d.getElementById("haiku-off").hidden && d.getElementById("haiku-on").hidden, "coming soon when " + mode);
  }
  {
    const { d } = await load("insurance-denial.html", "cap");
    ok(/budget/.test(d.getElementById("haiku-off-text").textContent), "cap message shown");
  }

  // 2. The privacy merge on the insurance page.
  const { w, d, sent } = await load("insurance-denial.html", "on");
  ok(d.getElementById("haiku-off").hidden && !d.getElementById("haiku-on").hidden, "Option C shown when key is set");
  const f = (k) => d.querySelector('#fill [data-key="' + k + '"]');
  const p = (k) => d.querySelector('[data-private="' + k + '"]');
  type(w, f("name"), "Jane Q Doe");
  f("state").value = "Florida"; f("state").dispatchEvent(new w.Event("change", { bubbles: true }));
  type(w, f("insurer"), "Caremark");
  type(w, f("history"),
    "Jane Doe here. Jane has tried 3 meters. My member number is ABC 123-456, " +
    "born 01/02/1980, I live at 12 Ocean Way, Springfield IL. Call 217-555-0142 or jane@example.com. " +
    "Doe family history. My friend's email is pal@example.org and her ID 4445556667. I will keep trying.");
  type(w, p("member_id"), "ABC-123-456");
  type(w, p("dob"), "1-2-1980");
  type(w, p("address"), "12 Ocean Way\nSpringfield, IL 62701");
  type(w, p("phone"), "(217) 555-0142");
  type(w, p("email"), "Jane@Example.com");
  ok(JSON.parse(w.localStorage.getItem("advocate.private.v1")).member_id === "ABC-123-456", "private details saved on device");
  ok(!(w.localStorage.getItem("advocate.v1") || "").includes("ABC-123-456"), "private details kept out of the Option B box");

  d.getElementById("haiku-preview-btn").click();
  const preview = d.getElementById("haiku-preview").textContent;
  const leaks = ["Jane", "Doe", "ABC", "123-456", "1980", "Ocean Way", "555-0142", "jane@example.com", "Jane@Example.com"];
  leaks.forEach((s) => ok(!preview.includes(s), "scrubbed from preview: " + s));
  ["{{MY_NAME}}", "{{MY_FIRST_NAME}}", "{{MY_LAST_NAME}}", "{{MEMBER_ID}}", "{{DOB}}", "{{STREET}}", "{{PHONE}}", "{{EMAIL}}"].forEach(
    (t) => ok(preview.includes(t), "token in preview: " + t));
  ok(preview.includes("I will keep trying"), "ordinary words survive (\"will\" is not a name)");
  ok(preview.includes("Caremark") && preview.includes("Florida"), "non-private answers are sent");
  ok(preview.includes(PROMPTS["insurance-denial"].tail), "preview contains the prompt's fixed tail (server will accept it)");
  const flags = Array.from(d.querySelectorAll("#haiku-preview mark.flag")).map((m) => m.textContent);
  ok(flags.includes("pal@example.org") && flags.includes("4445556667"), "un-typed email + long number flagged: " + flags);
  ok(!d.getElementById("haiku-flags").hidden, "flag warning shown");
  ok(d.querySelectorAll("#haiku-preview mark.tok").length >= 8, "tokens highlighted in preview");

  // 3. Send sends EXACTLY the preview.
  w.__nextLetter = {
    status: "done",
    letter: "Dear Caremark,\nRe: member {{MEMBER_ID}}, born {{ DOB }}\nI, {{MY_NAME}}, appeal. Claim {{CLAIM_NUMBER}}. " +
      "See https://www.healthcare.gov/appeal-insurance-company-decision/. Florida Stat. 627.42393 UNVERIFIED. Date: [date of denial]\n{{MY_NAME}}\n{{ADDRESS}}\n{{WHATEVER}}",
    sources: [{ url: "https://www.healthcare.gov/appeal-insurance-company-decision/", title: "Appeals" }, { url: "javascript:alert(1)", title: "bad" }],
    cut_off: false,
  };
  d.getElementById("haiku-send").click();
  await wait(50);
  const post = sent.find((s) => s.url === "/api/write");
  const body = JSON.parse(post.opts.body);
  ok(body.message === preview && body.prompt_id === "insurance-denial", "sent body is exactly the preview");
  ok(post.opts.credentials === "omit", "no cookies sent");
  leaks.forEach((s) => ok(!post.opts.body.includes(s), "not in the request body: " + s));

  // 4. Merge-back on the device, highlighted.
  const letter = d.getElementById("haiku-letter");
  ok(!d.getElementById("haiku-result").hidden, "letter shown");
  const merged = Array.from(letter.querySelectorAll("mark.merged")).map((m) => m.textContent);
  ok(merged.includes("ABC-123-456") && merged.includes("1-2-1980") && merged.includes("Jane Q Doe"), "real values merged back: " + merged);
  ok(merged.includes("12 Ocean Way\nSpringfield, IL 62701"), "address merged back");
  const missing = Array.from(letter.querySelectorAll("mark.missing")).map((m) => m.textContent);
  ok(missing.includes("[YOUR CLAIM, CASE OR REFERENCE NUMBER]") && missing.includes("[date of denial]") && missing.includes("{{WHATEVER}}"),
    "blanks + unknown tokens highlighted as missing: " + missing);
  ok(letter.querySelector("mark.unv") && letter.querySelector("mark.unv").textContent === "UNVERIFIED", "UNVERIFIED highlighted");
  const a = letter.querySelector("a");
  ok(a && a.getAttribute("href") === "https://www.healthcare.gov/appeal-insurance-company-decision/" && a.rel.includes("noopener"), "links clickable, trailing dot trimmed");
  const srcLinks = Array.from(d.querySelectorAll("#haiku-source-list a")).map((x) => x.getAttribute("href"));
  ok(srcLinks.length === 1 && srcLinks[0].startsWith("https://"), "only http(s) sources listed: " + srcLinks);
  const plain = w.__advocateHaiku.mergedPlain(w.__nextLetter.letter, w.__advocateHaiku.tokenValues());
  ok(plain.includes("member ABC-123-456, born 1-2-1980") && plain.includes("I, Jane Q Doe, appeal") && !plain.includes("{{MY_NAME}}"), "copy text is merged plain text");
  ok(letter.innerHTML.indexOf("<script") === -1, "no HTML injected");

  // 5. Model HTML is shown as text, never run.
  w.__nextLetter = { status: "done", letter: "<img src=x onerror=alert(1)> {{MY_NAME}}", sources: [] };
  d.getElementById("haiku-preview-btn").click();
  d.getElementById("haiku-send").click();
  await wait(50);
  ok(!letter.querySelector("img") && letter.textContent.includes("<img"), "model output rendered as text");

  // 6. Stale preview: changing the form means preview again.
  d.getElementById("haiku-preview-btn").click();
  type(w, f("insurer"), "Caremark PBM");
  ok(d.getElementById("haiku-preview-wrap").hidden, "editing hides the stale preview");
  const before = sent.filter((s) => s.url === "/api/write").length;
  d.getElementById("haiku-send").click();
  await wait(20);
  ok(sent.filter((s) => s.url === "/api/write").length === before, "can't send a stale preview");

  // 7. Full-details mode sends real details, with the choice visible.
  d.querySelector('input[name="haiku-mode"][value="full"]').click();
  d.querySelector('input[name="haiku-mode"][value="full"]').dispatchEvent(new w.Event("change", { bubbles: true }));
  ok(!d.getElementById("full-note").hidden, "full-details note shown");
  d.getElementById("haiku-preview-btn").click();
  const full = d.getElementById("haiku-preview").textContent;
  ok(full.includes("Jane Q Doe") && full.includes("Member, account or ID number: ABC-123-456") && !full.includes("{{MY_NAME}}"), "full mode sends real details");
  ok(full.includes("Mailing address: 12 Ocean Way, Springfield, IL 62701"), "full mode address on one line");

  // 8. Clear buttons erase the private box too.
  d.getElementById("clear-all").click();
  ok(w.localStorage.getItem("advocate.private.v1") === null && p("member_id").value === "", "clear erases private details");
  ok(d.getElementById("haiku-result").hidden, "clear hides the letter");

  // 9. Errors are plain words.
  {
    const r = await load("insurance-denial.html", { write: { error: "rate_limited", reason: "per_hour" } });
    // status says enabled? our fake returns {enabled:false} for object modes; force the panel on for this test
    r.d.getElementById("haiku-on").hidden = false;
    r.d.getElementById("haiku-preview-btn").click();
    r.d.getElementById("haiku-send").click();
    await wait(30);
    ok(/limit/.test(r.d.getElementById("haiku-status").textContent), "rate limit explained in plain words");
  }

  // 10. School page: the student's name is a private detail too.
  {
    const r = await load("school-iep-504.html", "on");
    const sf = (k) => r.d.querySelector('#fill [data-key="' + k + '"]');
    type(r.w, sf("student"), "Luna Park");
    type(r.w, sf("concerns"), "Luna struggles with reading; Park is her last name.");
    r.d.getElementById("haiku-preview-btn").click();
    const pv = r.d.getElementById("haiku-preview").textContent;
    ok(!pv.includes("Luna") && !/\bPark\b/.test(pv) && pv.includes("{{STUDENT_NAME}}"), "student name scrubbed");
  }

  // 11. World page works the same way.
  {
    const r = await load("world-benefits.html", "on");
    type(r.w, r.d.querySelector('#fill [data-key="name"]'), "Amara Okafor");
    type(r.w, r.d.querySelector('#fill [data-key="reason"]'), "They wrote to Amara Okafor saying no.");
    r.d.getElementById("haiku-preview-btn").click();
    const pv = r.d.getElementById("haiku-preview").textContent;
    ok(!pv.includes("Amara") && pv.includes(PROMPTS["world-benefits"].tail), "world prompt scrubbed and accepted");
  }

  // 12. Every prompt page has Option C, coming-soon by default, and loads haiku.js; other pages don't.
  for (const file of fs.readdirSync(path.join(SITE, "p"))) {
    const h = fs.readFileSync(path.join(SITE, "p", file), "utf8");
    ok(h.includes('id="option-c"') && /<div id="haiku-on" hidden>/.test(h) && h.includes("assets/haiku.js"), "Option C on " + file);
    ok(h.includes("Claude Haiku, an AI made by Anthropic") && h.includes("not legal or medical advice") && h.includes("988") && h.includes("privacy.claude.com"), "disclosures on " + file);
  }
  for (const file of ["index.html", "how.html", "haiku.html"]) {
    ok(!fs.readFileSync(path.join(SITE, file), "utf8").includes("haiku.js"), "no haiku.js on " + file);
  }

  // 13. 🆘 Crisis path: ambiguous -> one question -> "I'm safe" resends with the one line -> letter.
  {
    const r = await load("debt-validation.html", "on");
    const panel = r.d.getElementById("human-now");
    ok(panel && !panel.open, "crisis panel present and closed by default");
    ok(r.d.getElementById("crisis-country").value === "US", "US page starts on US lines");
    const visible = () => Array.from(r.d.querySelectorAll("#crisis-countries .country")).filter((c) => !c.hidden).map((c) => c.getAttribute("data-country"));
    ok(visible().join() === "US", "only the chosen country shows: " + visible());
    const hrefs = Array.from(panel.querySelectorAll("a")).map((a) => a.getAttribute("href"));
    ok(hrefs.includes("tel:911") && hrefs.includes("sms:988") && hrefs.includes("tel:988") && hrefs.includes("sms:741741?&body=HOME"), "US links: 911, 988 call+text, 741741");
    ok(hrefs.some((h) => decodeURIComponent(h) === "sms:?&body=I'm having a rough night and could use a human. Can you text or call me?"), "text-a-person sms: button pre-filled");
    ok(hrefs.some((h) => h.startsWith("mailto:?subject=")), "email option is a mailto: (person's own app)");
    ok(hrefs.every((h) => /^(tel:|sms:|mailto:|https:\/\/)/.test(h)), "panel links are tel/sms/mailto/https only");
    ok(/not a crisis line/.test(panel.textContent) && /peer support, not crisis counseling/.test(panel.textContent), "panel says plainly: not a crisis line, peer support");
    ok(/a person you trust who is not part of the danger/i.test(panel.textContent), "Grok's wording");
    const writes = () => r.sent.filter((s) => s.url === "/api/write");
    r.d.getElementById("haiku-preview-btn").click();
    r.w.__nextLetter = { status: "done", letter: "[[ASK_FIRST]]\nBefore I write anything: did you mean this claim, or something bigger?", sources: [] };
    r.d.getElementById("haiku-send").click();
    await wait(50);
    ok(!r.d.getElementById("haiku-checkin").hidden && r.d.getElementById("haiku-result").hidden, "ambiguous: check-in shown, no letter");
    ok(!r.d.getElementById("haiku-checkin-text").textContent.includes("[[ASK_FIRST]]"), "marker stripped");
    ok(!panel.open, "ambiguous: panel not forced open");
    const first = JSON.parse(writes()[0].opts.body).message;
    r.w.__nextLetter = { status: "done", letter: "Dear collector, ... {{MY_NAME}}", sources: [] };
    r.d.getElementById("checkin-safe").click();
    await wait(50);
    const second = JSON.parse(writes()[1].opts.body).message;
    const line = JSON.parse(r.d.getElementById("prompt-data").textContent).checkin_line;
    ok(second === first + "\n\n" + line, "\"I'm safe\" resends the same message plus exactly one line");
    ok(r.d.getElementById("checkin-safe-note").textContent.includes(line), "the added line is shown before sending");
    ok(!r.d.getElementById("haiku-result").hidden && r.d.getElementById("haiku-checkin").hidden, "back to the letter");

    // "It's something bigger" opens the panel, default order, sends nothing.
    r.d.getElementById("haiku-preview-btn").click();
    r.w.__nextLetter = { status: "done", letter: "[[ASK_FIRST]]\nDid you mean the claim?", sources: [] };
    r.d.getElementById("haiku-send").click();
    await wait(50);
    const n = writes().length;
    r.d.getElementById("checkin-bigger").click();
    ok(panel.open && !panel.classList.contains("imminent") && writes().length === n, "something bigger: panel opens, nothing sent");

    // Clear signal: SAFETY_FIRST opens the panel with the emergency number leading, no letter.
    panel.open = false;
    r.w.__nextLetter = { status: "done", letter: "[[SAFETY_FIRST]]\nI'm really glad you told me. I'm an AI...", sources: [] };
    r.d.getElementById("haiku-preview-btn").click();
    r.d.getElementById("haiku-send").click();
    await wait(50);
    ok(panel.open && panel.classList.contains("imminent"), "clear signal: panel open, emergency first");
    ok(!r.d.getElementById("haiku-safety").hidden && r.d.getElementById("haiku-result").hidden && r.d.getElementById("haiku-checkin").hidden, "clear signal: her words, no letter, no question");
    ok(!r.d.getElementById("haiku-safety-text").textContent.includes("[[SAFETY_FIRST]]"), "marker stripped (safety)");
    ok(r.w.localStorage.getItem("advocate.private.v1") === null || !r.w.localStorage.getItem("advocate.private.v1").includes("crisis"), "nothing about the crisis path stored");
    ok(!Object.keys(r.w.localStorage).some((k) => /crisis|country/i.test(k)), "country pick not stored");
  }
  // 14. World page: typed country picks the checked lines; unknown -> Somewhere else.
  {
    const r = await load("world-housing.html", "no_key", { "advocate.v1": JSON.stringify({ shared: { country: "New Zealand" }, prompts: {} }) });
    ok(r.d.getElementById("crisis-country").value === "NZ", "typed New Zealand -> NZ lines");
    const r2 = await load("world-housing.html", "no_key", { "advocate.v1": JSON.stringify({ shared: { country: "Germany" }, prompts: {} }) });
    ok(r2.d.getElementById("crisis-country").value === "ELSEWHERE", "unchecked country -> Somewhere else");
    const els = r2.d.querySelector('.country[data-country="ELSEWHERE"]');
    ok(els && !els.hidden && els.innerHTML.includes("findahelpline.com"), "Somewhere else -> findahelpline.com");
    ok(!r2.d.getElementById("human-now").closest("#haiku-on"), "crisis panel visible even while Option C is off");
  }
  // 15. Every number in crisis_lines.py is in the system prompt, and the prompt carries the dates.
  {
    const sp = fs.readFileSync(path.join(__dirname, "system_prompt.txt"), "utf8");
    const cl = fs.readFileSync(path.join(__dirname, "..", "crisis_lines.py"), "utf8");
    const verified = /VERIFIED_ON = "([\d-]+)"/.exec(cl)[1], review = /REVIEW_BY = "([\d-]+)"/.exec(cl)[1];
    ok(sp.includes(verified) && sp.includes(review), "system prompt carries the verified + review dates");
    for (const m of cl.matchAll(/label="([^"]+)"/g)) {
      const nums = m[1].match(/\d[\d ]*\d|\d/g) || [];
      nums.forEach((num) => ok(sp.includes(num.trim()), "system prompt has " + num.trim() + " (" + m[1] + ")"));
    }
    for (const m of cl.matchAll(/emergency="([^"]+)"/g)) { ok(sp.includes("emergency " + m[1]), "system prompt has emergency " + m[1]); }
    ok(!/support@/.test(sp) && !fs.readdirSync(path.join(SITE, "p")).some((f) => fs.readFileSync(path.join(SITE, "p", f), "utf8").includes("support@")), "no server email anywhere");
  }
  console.log(passes + " passed, " + failures + " failed");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
