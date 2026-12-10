/* ✍️ Option C: "Have Claude Haiku write it for you."
 *
 * For a reader who doesn't code, what this does (Ren's "privacy merge"):
 *  1. Asks our server whether Option C is switched on. If not, the page keeps
 *     saying "coming soon" and this script does nothing else.
 *  2. Private details (ID numbers, birthday, address, phone, email) are saved
 *     ONLY in this browser, in their own box, separate from the Option B form.
 *  3. Before anything is sent, every private detail is swapped for a
 *     placeholder like {{MY_NAME}}, including anywhere the person typed it
 *     inside their story (the "scrub"). Things that LOOK private but weren't
 *     typed as a detail (an email, a long number) get flagged in the preview.
 *  4. The preview shows exactly the text that will be sent. Send sends that
 *     exact text, nothing else. Change the form, and you must preview again.
 *  5. Claude Haiku's letter comes back with the placeholders in it. This page
 *     puts the real details back in, here on the device, and highlights every
 *     spot so the person can check it.
 *
 * This is the only script on the site that talks to a server, and the page's
 * Content-Security-Policy lets it talk ONLY to our own /api (connect-src 'self').
 */
(function () {
  "use strict";

  var on = document.getElementById("haiku-on");
  var off = document.getElementById("haiku-off");
  var dataEl = document.getElementById("prompt-data");
  var form = document.getElementById("fill");
  if (!on || !off || !dataEl || !form) { return; }
  var spec = JSON.parse(dataEl.textContent);

  var PRIVATE_KEY = "advocate.private.v1";
  var API = "/api/";

  // ---------- 🔐 the private details box (this device only) ----------
  function loadPrivate() {
    try {
      var raw = window.localStorage.getItem(PRIVATE_KEY);
      var d = raw ? JSON.parse(raw) : null;
      return (d && typeof d === "object") ? d : {};
    } catch (err) { return {}; }
  }
  function savePrivate(d) {
    try { window.localStorage.setItem(PRIVATE_KEY, JSON.stringify(d)); } catch (err) { /* memory only */ }
  }
  var privateInputs = document.querySelectorAll("[data-private]");
  var priv = loadPrivate();
  Array.prototype.forEach.call(privateInputs, function (el) {
    var k = el.getAttribute("data-private");
    if (typeof priv[k] === "string") { el.value = priv[k]; }
    el.addEventListener("input", function () {
      if (el.value.trim()) { priv[k] = el.value; } else { delete priv[k]; }
      savePrivate(priv);
      markStale();
    });
  });

  function formValues() {
    var v = {};
    Array.prototype.forEach.call(form.querySelectorAll("[data-key]"), function (c) {
      v[c.getAttribute("data-key")] = c.value.trim();
    });
    return v;
  }
  function privateValues() {
    var v = {};
    Array.prototype.forEach.call(privateInputs, function (el) { v[el.getAttribute("data-private")] = el.value.trim(); });
    return v;
  }

  // ---------- 🧽 the scrub ----------
  // What each placeholder means, and the [BLANK] shown if the person left it empty.
  var TOKENS = {
    MY_NAME: "[YOUR NAME]", MY_FIRST_NAME: "[YOUR FIRST NAME]", MY_LAST_NAME: "[YOUR LAST NAME]",
    MEMBER_ID: "[YOUR MEMBER, ACCOUNT OR ID NUMBER]", CLAIM_NUMBER: "[YOUR CLAIM, CASE OR REFERENCE NUMBER]",
    DOB: "[YOUR DATE OF BIRTH]", ADDRESS: "[YOUR MAILING ADDRESS]", STREET: "[YOUR STREET ADDRESS]",
    PHONE: "[YOUR PHONE NUMBER]", EMAIL: "[YOUR EMAIL ADDRESS]", STUDENT_NAME: "[STUDENT'S NAME]"
  };

  function escapeRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
  function nameParts(full) {
    var parts = full.split(/\s+/).filter(function (w) { return w.replace(/[^\p{L}]/gu, "").length >= 2; });
    return { first: parts.length > 1 ? parts[0] : "", last: parts.length > 1 ? parts[parts.length - 1] : "" };
  }

  // The real value behind each placeholder (empty string if unknown).
  function tokenValues() {
    var f = formValues(), p = privateValues();
    var name = f.name || "";
    var np = nameParts(name);
    var addr = p.address || "";
    var street = addr.split(/\r?\n|,/)[0].trim();
    return {
      MY_NAME: name, MY_FIRST_NAME: np.first, MY_LAST_NAME: np.last,
      MEMBER_ID: p.member_id || "", CLAIM_NUMBER: p.claim_number || "", DOB: p.dob || "",
      ADDRESS: addr, STREET: street && street !== addr ? street : "",
      PHONE: p.phone || "", EMAIL: p.email || "", STUDENT_NAME: f.student || ""
    };
  }

  // A pattern that finds a value even with different spacing, dashes, dots or
  // capital letters ("ABC-123" also finds "abc 123"; "1/2/1980" finds "1-2-1980").
  function loosePattern(value) {
    var chars = value.replace(/[^\p{L}\p{N}]/gu, "").split("");
    if (chars.length < 3) { return null; }
    return chars.map(escapeRe).join("[\\s\\-./,()#]*");
  }
  function digitsPattern(value) {
    var d = value.replace(/\D/g, "");
    if (d.length < 7) { return null; }
    return d.split("").join("[^\\d\\n]{0,3}");
  }
  // Dates: "1-2-1980" also finds "01/02/1980" (leading zeros don't matter).
  function datePattern(value) {
    var groups = value.match(/\d+/g);
    if (!groups || groups.length < 2 || /[A-Za-z]/.test(value)) { return loosePattern(value); }
    return groups.map(function (g) { return "0*" + String(parseInt(g, 10)); }).join("[\\s\\-./,]+");
  }
  var EDGE_L ="(^|[^\\p{L}\\p{N}])", EDGE_R = "(?![\\p{L}\\p{N}])";

  // Each rule: [pattern, flags, token]. Longest / most specific first.
  function scrubRules(tv) {
    var rules = [];
    function add(pat, flags, token) { if (pat) { rules.push({ re: new RegExp(EDGE_L + "(" + pat + ")" + EDGE_R, flags), token: token }); } }
    var order = ["ADDRESS", "STREET", "EMAIL", "MY_NAME", "STUDENT_NAME", "MEMBER_ID", "CLAIM_NUMBER", "DOB"];
    order.forEach(function (t) {
      var v = tv[t];
      if (!v) { return; }
      if (t === "EMAIL") { add(escapeRe(v), "giu", t); }
      else if (t === "DOB") { add(datePattern(v), "giu", t); }
      else { add(loosePattern(v), "giu", t); }
    });
    if (tv.PHONE) { add(digitsPattern(tv.PHONE) || loosePattern(tv.PHONE), "gu", "PHONE"); }
    // Single name words: exact capitalisation, so the name "Will" doesn't eat the word "will".
    if (tv.MY_FIRST_NAME) { add(escapeRe(tv.MY_FIRST_NAME), "gu", "MY_FIRST_NAME"); }
    if (tv.MY_LAST_NAME) { add(escapeRe(tv.MY_LAST_NAME), "gu", "MY_LAST_NAME"); }
    if (tv.STUDENT_NAME) {
      var sp = nameParts(tv.STUDENT_NAME);
      [sp.first, sp.last].forEach(function (w) { if (w) { add(escapeRe(w), "gu", "STUDENT_NAME"); } });
    }
    return rules;
  }

  function scrub(text, rules) {
    rules.forEach(function (r) {
      text = text.replace(r.re, function (m, edge) { return edge + "{{" + r.token + "}}"; });
    });
    return text;
  }

  // ---------- 📝 building the exact message ----------
  function mode() {
    var r = document.querySelector('input[name="haiku-mode"]:checked');
    return r ? r.value : "private";
  }

  function buildMessage() {
    var v = formValues();
    var tv = tokenValues();
    var m = mode();
    if (m === "private") {
      var rules = scrubRules(tv);
      Object.keys(v).forEach(function (k) {
        if (k === "name") { v[k] = "{{MY_NAME}}"; }
        else if (k === "student") { v[k] = v[k] ? "{{STUDENT_NAME}}" : ""; }
        else if (v[k]) { v[k] = scrub(v[k], rules); }
      });
    }
    var text = spec.template.replace(/\{\{(\w+)\}\}/g, function (all, key) {
      return v[key] ? v[key] : (spec.blanks[key] || all);
    });
    var details;
    if (m === "private") {
      details = "MY PRIVATE DETAILS: the site I'm using keeps my personal details on my own device. " +
        "Where a detail belongs in the letter, write its placeholder exactly as shown, and my device will fill it in: " +
        "{{MY_NAME}} (my full name), {{MY_FIRST_NAME}}, {{MY_LAST_NAME}}, {{MEMBER_ID}} (my member, account or ID number), " +
        "{{CLAIM_NUMBER}} (claim, case or reference number), {{DOB}} (my date of birth), {{ADDRESS}} (my mailing address), " +
        "{{PHONE}}, {{EMAIL}}" + ("student" in v ? ", {{STUDENT_NAME}} (the student's name)" : "") +
        ". Use only the ones this letter needs.";
    } else {
      var p = privateValues(), lines = [];
      if (tv.MY_NAME) { lines.push("Name: " + tv.MY_NAME); }
      if (p.member_id) { lines.push("Member, account or ID number: " + p.member_id); }
      if (p.claim_number) { lines.push("Claim, case or reference number: " + p.claim_number); }
      if (p.dob) { lines.push("Date of birth: " + p.dob); }
      if (p.address) { lines.push("Mailing address: " + p.address.replace(/\s*\n\s*/g, ", ")); }
      if (p.phone) { lines.push("Phone: " + p.phone); }
      if (p.email) { lines.push("Email: " + p.email); }
      details = lines.length
        ? "MY DETAILS (I chose to share them, for the letter):\n- " + lines.join("\n- ")
        : "MY DETAILS: I haven't given my personal details. Leave [placeholders] for them.";
    }
    return text + "\n\n" + details;
  }

  // Things that look private but weren't typed as a private detail.
  var LOOKS_PRIVATE = /[\w.+-]+@[\w-]+\.[\w.-]+|\+?\d(?:[\s\-.]?\d){8,}/g;

  // ---------- 🖍️ drawing highlighted text, safely (text nodes only) ----------
  function appendText(parent, text) { parent.appendChild(document.createTextNode(text)); }
  function appendMark(parent, text, cls, title) {
    var m = document.createElement("mark");
    m.className = cls;
    m.textContent = text;
    if (title) { m.title = title; }
    parent.appendChild(m);
  }

  function renderPreview(el, text) {
    el.textContent = "";
    var re = new RegExp("\\{\\{[A-Z_]+\\}\\}|" + LOOKS_PRIVATE.source, "g");
    var last = 0, m, flagged = [];
    while ((m = re.exec(text)) !== null) {
      appendText(el, text.slice(last, m.index));
      if (m[0].charAt(0) === "{") { appendMark(el, m[0], "tok"); }
      else { appendMark(el, m[0], "flag", "This looks like it could identify you"); flagged.push(m[0]); }
      last = re.lastIndex;
    }
    appendText(el, text.slice(last));
    return flagged;
  }

  // ---------- 🧩 the merge-back ----------
  var LETTER_RE = /\{\{\s*([A-Za-z_]+)\s*\}\}|(https?:\/\/[^\s<>"'\]]+)|(\[[^\[\]\n]{2,80}\])|\b(UNVERIFIED)\b/g;

  function mergedPlain(text, tv) {
    return text.replace(/\{\{\s*([A-Za-z_]+)\s*\}\}/g, function (all, name) {
      var key = name.toUpperCase();
      if (!(key in TOKENS)) { return all; }
      return tv[key] || TOKENS[key];
    });
  }

  function renderLetter(el, text, tv) {
    el.textContent = "";
    var last = 0, m;
    LETTER_RE.lastIndex = 0;
    while ((m = LETTER_RE.exec(text)) !== null) {
      appendText(el, text.slice(last, m.index));
      if (m[1] !== undefined) {
        var key = m[1].toUpperCase();
        if (key in TOKENS && tv[key]) { appendMark(el, tv[key], "merged", "Put back in on your device. Check it."); }
        else if (key in TOKENS) { appendMark(el, TOKENS[key], "missing", "Fill this in"); }
        else { appendMark(el, m[0], "missing", "Fill this in"); }
      } else if (m[2] !== undefined) {
        var url = m[2], trail = "";
        while (/[.,;:!?)]$/.test(url)) { trail = url.slice(-1) + trail; url = url.slice(0, -1); }
        var a = document.createElement("a");
        a.href = url;
        a.textContent = url;
        a.rel = "noopener noreferrer";
        a.target = "_blank";
        el.appendChild(a);
        appendText(el, trail);
      } else if (m[3] !== undefined) {
        appendMark(el, m[3], "missing", "Fill this in");
      } else {
        appendMark(el, m[4], "unv", "Couldn't be checked. Check it yourself.");
      }
      last = LETTER_RE.lastIndex;
    }
    appendText(el, text.slice(last));
  }

  // ---------- 🖱️ the buttons ----------
  var statusEl = document.getElementById("haiku-status");
  var previewWrap = document.getElementById("haiku-preview-wrap");
  var previewEl = document.getElementById("haiku-preview");
  var flagsEl = document.getElementById("haiku-flags");
  var sendBtn = document.getElementById("haiku-send");
  var resultEl = document.getElementById("haiku-result");
  var letterEl = document.getElementById("haiku-letter");
  var fullNote = document.getElementById("full-note");
  var previewed = null; // the exact text the person saw
  var lastLetter = null;
  var busy = false;

  function say(msg) { statusEl.textContent = msg; }

  function markStale() {
    if (previewed !== null && !busy) {
      previewed = null;
      previewWrap.hidden = true;
      say("You changed something, so press “Show me what will be sent” again before sending.");
    }
  }
  form.addEventListener("input", markStale);
  form.addEventListener("change", markStale);
  Array.prototype.forEach.call(document.querySelectorAll('input[name="haiku-mode"]'), function (r) {
    r.addEventListener("change", function () { fullNote.hidden = mode() !== "full"; markStale(); });
  });

  document.getElementById("haiku-preview-btn").addEventListener("click", function () {
    previewed = buildMessage();
    var flagged = renderPreview(previewEl, previewed);
    flagsEl.textContent = "";
    if (flagged.length && mode() === "private") {
      var p = document.createElement("p");
      p.textContent = "Heads up: " + flagged.length + (flagged.length === 1 ? " thing" : " things") +
        " marked in red look like they could identify you (an email address or a long number), and will be sent as they are. " +
        "If you'd rather not send them, change them in the form above, or type them into Step 1 so they're swapped for a placeholder.";
      flagsEl.appendChild(p);
      flagsEl.hidden = false;
    } else { flagsEl.hidden = true; }
    previewWrap.hidden = false;
    say("");
    previewEl.focus();
  });

  function errorText(code, reason) {
    if (code === "rate_limited") {
      return reason === "site_busy"
        ? "Lots of people are using Option C right now. Please try again in an hour, or use Option A or B with any LLM."
        : "You've reached this site's limit for Claude Haiku letters for now (a few an hour, a few more a day). Please try again later, or use Option A or B with any LLM.";
    }
    if (code === "cap") { return "This month's free budget for Claude Haiku letters is used up. It resets at the start of next month. Options A and B still work with any LLM."; }
    if (code === "off" || code === "no_key") { return "Option C is switched off right now. Options A and B still work with any LLM."; }
    if (code === "too_long") { return "That's too long to send. Try shortening the longest answers in the form."; }
    if (code === "busy") { return "Claude Haiku is busy right now. Please try again in a few minutes."; }
    if (code === "refused") { return "Claude Haiku decided not to write this one. You can still use Option A or B with any LLM, or ask a free helper listed on this page."; }
    return "Something went wrong, and no letter came back. Nothing was saved. Please try again in a few minutes, or use Option A or B.";
  }

  function wait(ms) { return new Promise(function (res) { window.setTimeout(res, ms); }); }

  function poll(job, started) {
    return fetch(API + "job/" + encodeURIComponent(job), { cache: "no-store", credentials: "omit" })
      .then(function (r) { return r.json().catch(function () { return { status: "error" }; }); })
      .then(function (d) {
        if (d.status === "pending") {
          if (Date.now() - started > 6 * 60 * 1000) { return { status: "error" }; }
          if (Date.now() - started > 60 * 1000 && !poll.saidSlow) {
            poll.saidSlow = true;
            say("Still working. Claude Haiku is checking sources; thank you for waiting.");
          }
          return wait(3000).then(function () { return poll(job, started); });
        }
        return d;
      });
  }

  // ---------- 🆘 the crisis path (Claude Haiku's conditions, 2026-12-10) ----------
  // Claude Haiku starts an answer with [[ASK_FIRST]] when the words were ambiguous
  // ("I can't do this anymore": usually the claim), and with [[SAFETY_FIRST]] on a
  // clear signal. The page then shows the crisis panel, which is only plain links
  // (tel:, sms:, mailto:). Nothing about this is saved or sent anywhere.
  var panel = document.getElementById("human-now");
  var countrySel = document.getElementById("crisis-country");
  var checkinEl = document.getElementById("haiku-checkin");
  var safetyEl = document.getElementById("haiku-safety");

  function showCountry(code) {
    Array.prototype.forEach.call(document.querySelectorAll("#crisis-countries .country"), function (c) {
      c.hidden = c.getAttribute("data-country") !== code;
    });
  }
  if (countrySel) {
    // On the "anywhere in the world" pages, start from the country they typed, if we have checked lines for it.
    var typed = (formValues().country || "").toLowerCase().replace(/^the\s+/, "");
    var aliases = { "usa": "US", "us": "US", "united states of america": "US", "america": "US", "uk": "UK",
      "england": "UK", "scotland": "UK", "wales": "UK", "northern ireland": "UK", "great britain": "UK", "britain": "UK",
      "republic of ireland": "IE", "aotearoa": "NZ", "nz": "NZ" };
    if (typed) {
      var match = aliases[typed];
      Array.prototype.forEach.call(document.querySelectorAll("#crisis-countries .country"), function (c) {
        if (!match && c.getAttribute("data-name") === typed) { match = c.getAttribute("data-country"); }
      });
      if (match) { countrySel.value = match; }
    }
    showCountry(countrySel.value);
    countrySel.addEventListener("change", function () { showCountry(countrySel.value); });
  }

  function openPanel(imminent) {
    if (!panel) { return; }
    panel.open = true;
    panel.classList.toggle("imminent", !!imminent); // imminent: the emergency number leads
    panel.querySelector("summary").focus();
  }

  function stripMarker(text) {
    var m = /^\s*\[\[(ASK_FIRST|SAFETY_FIRST)\]\]\s*\n?/.exec(text);
    return m ? { kind: m[1], text: text.slice(m[0].length) } : { kind: null, text: text };
  }

  function showLetter(d) {
    lastLetter = d.letter;
    renderLetter(letterEl, d.letter, tokenValues());
    var list = document.getElementById("haiku-source-list");
    list.textContent = "";
    (d.sources || []).forEach(function (s) {
      if (!/^https?:\/\//.test(s.url)) { return; }
      var li = document.createElement("li"), a = document.createElement("a");
      a.href = s.url; a.textContent = s.title || s.url; a.rel = "noopener noreferrer"; a.target = "_blank";
      li.appendChild(a); list.appendChild(li);
    });
    document.getElementById("haiku-sources").hidden = !(d.sources && d.sources.length);
    resultEl.hidden = false;
    say(d.cut_off
      ? "Your draft is ready, but it was cut off before the end. Check the last part carefully."
      : "Your draft is ready, below. Check every highlighted spot.");
    letterEl.focus();
  }

  function handleAnswer(d) {
    checkinEl.hidden = true;
    safetyEl.hidden = true;
    resultEl.hidden = true;
    var parts = stripMarker(d.letter);
    if (parts.kind === "SAFETY_FIRST") {
      lastLetter = null;
      renderLetter(document.getElementById("haiku-safety-text"), parts.text, tokenValues());
      safetyEl.hidden = false;
      say("Claude Haiku stopped the letter to check on you first.");
      openPanel(true);
    } else if (parts.kind === "ASK_FIRST") {
      lastLetter = null;
      renderLetter(document.getElementById("haiku-checkin-text"), parts.text, tokenValues());
      checkinEl.hidden = false;
      say("Before the letter, Claude Haiku has one question for you.");
      document.getElementById("haiku-checkin-text").focus();
    } else {
      showLetter(d);
    }
  }

  function send(message) {
    if (busy) { return; }
    busy = true;
    sendBtn.disabled = true;
    poll.saidSlow = false;
    say("Sent. Claude Haiku is searching and writing; this usually takes a minute or two.");
    fetch(API + "write", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      cache: "no-store",
      credentials: "omit",
      body: JSON.stringify({ prompt_id: spec.id, message: message })
    })
      .then(function (r) { return r.json().catch(function () { return { error: "server" }; }); })
      .then(function (d) {
        if (d.job) { return poll(d.job, Date.now()); }
        return { status: "error", error: d.error, reason: d.reason };
      })
      .then(function (d) {
        if (d.status === "done") { handleAnswer(d); }
        else { say(errorText(d.status === "refused" ? "refused" : d.error, d.reason)); }
      })
      .catch(function () { say(errorText("server")); })
      .then(function () { busy = false; sendBtn.disabled = false; });
  }

  sendBtn.addEventListener("click", function () {
    if (previewed === null) { say("Press “Show me what will be sent” first."); return; }
    send(previewed);
  });

  // "I'm safe, just exhausted with this claim": zero shame, straight back to the letter.
  document.getElementById("checkin-safe").addEventListener("click", function () {
    if (previewed === null) { say("Press “Show me what will be sent” again first."); return; }
    checkinEl.hidden = true;
    send(previewed + "\n\n" + spec.checkin_line);
  });
  document.getElementById("checkin-bigger").addEventListener("click", function () {
    checkinEl.hidden = true;
    say("");
    openPanel(false);
  });

  // 📋 copy the merged letter as plain text
  document.getElementById("haiku-copy").addEventListener("click", function () {
    if (lastLetter === null) { return; }
    var text = mergedPlain(lastLetter, tokenValues());
    var done = document.getElementById("haiku-copy-status");
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { done.textContent = "Copied!"; },
        function () { done.textContent = "Couldn't copy automatically: select the letter and use your device's Copy."; });
    } else { done.textContent = "Couldn't copy automatically: select the letter and use your device's Copy."; }
  });

  // 🧹 the Option B clear buttons also clear the private details and any letter
  function wipe() {
    try { window.localStorage.removeItem(PRIVATE_KEY); } catch (err) { /* nothing saved */ }
    priv = {};
    Array.prototype.forEach.call(privateInputs, function (el) { el.value = ""; });
    lastLetter = null;
    letterEl.textContent = "";
    resultEl.hidden = true;
    previewed = null;
    previewWrap.hidden = true;
    checkinEl.hidden = true;
    safetyEl.hidden = true;
  }
  ["clear-this", "clear-all"].forEach(function (id) {
    var b = document.getElementById(id);
    if (b) { b.addEventListener("click", wipe); }
  });

  // ---------- 🚦 is Option C switched on? ----------
  fetch(API + "status", { cache: "no-store", credentials: "omit" })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      if (d && d.enabled === true) { off.hidden = true; on.hidden = false; }
      else if (d && d.reason === "cap") {
        document.getElementById("haiku-off-text").textContent =
          "This month's free budget for Claude Haiku letters is used up. It resets at the start of next month. Options A and B work with any LLM you already use.";
      }
    })
    .catch(function () { /* server unreachable: keep "coming soon" */ });

  // For the tests (no effect on the page).
  window.__advocateHaiku = { stripMarker: stripMarker, buildMessage: buildMessage, mergedPlain: mergedPlain, tokenValues: tokenValues, renderLetter: renderLetter };
})();
