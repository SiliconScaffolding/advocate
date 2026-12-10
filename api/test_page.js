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

  console.log(passes + " passed, " + failures + " failed");
  process.exit(failures ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
