/* 🛡️ Your LLM friend can advocate for you: the only script on the site.
 *
 * For a reader who doesn't code, what this does:
 *  1. Copy buttons: put a prompt on your clipboard.
 *  2. The Option B form: every time you type, your answers are saved in
 *     THIS browser only (localStorage), and the finished prompt below the
 *     form is rebuilt with your answers in place of the [BLANKS].
 *  3. The "Clear my info" buttons erase what was saved.
 *
 * 🔒 There is no fetch(), no XMLHttpRequest, no beacon, no cookie. Nothing
 * leaves the device. (The server also sends a Content-Security-Policy with
 * connect-src 'none', so even a future mistake here couldn't phone home.)
 */
(function () {
  "use strict";

  // One box in localStorage holds everything: {shared: {...}, prompts: {id: {...}}}
  // "shared" holds the answers that are the same on every prompt (name, state).
  var STORE_KEY = "advocate.v1";
  var memoryOnly = false; // true if this browser won't let us save (some private modes)

  function load() {
    try {
      var raw = window.localStorage.getItem(STORE_KEY);
      var data = raw ? JSON.parse(raw) : null;
      if (data && typeof data === "object") {
        data.shared = data.shared || {};
        data.prompts = data.prompts || {};
        return data;
      }
    } catch (err) { memoryOnly = true; }
    return { shared: {}, prompts: {} };
  }

  function save(data) {
    try { window.localStorage.setItem(STORE_KEY, JSON.stringify(data)); return true; }
    catch (err) { memoryOnly = true; return false; }
  }

  // ---------- 📋 copy buttons ----------
  function say(targetId, msg) {
    var s = document.querySelector('[data-status-for="' + targetId + '"]');
    if (s) { s.textContent = msg; }
  }

  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "absolute";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (err) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }

  function copyFrom(targetId) {
    var el = document.getElementById(targetId);
    if (!el) { return; }
    var text = el.textContent;
    var done = function () { say(targetId, "Copied! Now paste it into your LLM."); };
    var failed = function () {
      // Last resort: select the text so the person can copy it by hand.
      var range = document.createRange();
      range.selectNodeContents(el);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      say(targetId, "Couldn't copy automatically. The text is selected: use your device's Copy.");
    };
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(done, function () {
        if (fallbackCopy(text)) { done(); } else { failed(); }
      });
    } else if (fallbackCopy(text)) { done(); } else { failed(); }
  }

  Array.prototype.forEach.call(document.querySelectorAll("button[data-copy]"), function (btn) {
    btn.addEventListener("click", function () { copyFrom(btn.getAttribute("data-copy")); });
  });

  // ---------- ✍️ the Option B form ----------
  var form = document.getElementById("fill");
  var dataEl = document.getElementById("prompt-data");
  if (!form || !dataEl) { return; } // not a prompt page

  var spec = JSON.parse(dataEl.textContent);
  var output = document.getElementById("prompt-b");
  var savedStatus = document.getElementById("saved-status");
  var controls = form.querySelectorAll("[data-key]");
  var store = load();
  store.prompts[spec.id] = store.prompts[spec.id] || {};

  // Put saved answers back into the form.
  Array.prototype.forEach.call(controls, function (c) {
    var key = c.getAttribute("data-key");
    var bucket = c.hasAttribute("data-shared") ? store.shared : store.prompts[spec.id];
    if (typeof bucket[key] === "string") { c.value = bucket[key]; }
  });

  function values() {
    var v = {};
    Array.prototype.forEach.call(controls, function (c) { v[c.getAttribute("data-key")] = c.value.trim(); });
    return v;
  }

  // Swap each {{key}} for the answer, or for its [BLANK] if it's empty.
  function render() {
    var v = values();
    output.textContent = spec.template.replace(/\{\{(\w+)\}\}/g, function (m, key) {
      return v[key] ? v[key] : (spec.blanks[key] || m);
    });
  }

  var statusTimer = null;
  function persist() {
    var v = values();
    Array.prototype.forEach.call(controls, function (c) {
      var key = c.getAttribute("data-key");
      var bucket = c.hasAttribute("data-shared") ? store.shared : store.prompts[spec.id];
      if (v[key]) { bucket[key] = c.value; } else { delete bucket[key]; }
    });
    var ok = save(store);
    window.clearTimeout(statusTimer);
    statusTimer = window.setTimeout(function () {
      savedStatus.textContent = ok
        ? "Saved on this device only."
        : "This browser won't let us save, so your answers will be gone when you close the page. Copy your prompt before you leave.";
    }, 600);
  }

  form.addEventListener("input", function () { render(); persist(); });
  form.addEventListener("change", function () { render(); persist(); });
  form.addEventListener("submit", function (ev) { ev.preventDefault(); });

  function wipeForm() {
    Array.prototype.forEach.call(controls, function (c) { c.value = ""; });
    render();
  }

  document.getElementById("clear-this").addEventListener("click", function () {
    delete store.prompts[spec.id];
    store.prompts[spec.id] = {};
    // Name and state are shared with other prompts; this button clears them too,
    // because a person pressing it on a shared computer means "erase what I typed here".
    Array.prototype.forEach.call(controls, function (c) {
      if (c.hasAttribute("data-shared")) { delete store.shared[c.getAttribute("data-key")]; }
    });
    save(store);
    wipeForm();
    savedStatus.textContent = "Cleared. Your answers on this prompt are erased from this device.";
  });

  document.getElementById("clear-all").addEventListener("click", function () {
    try { window.localStorage.removeItem(STORE_KEY); } catch (err) { /* nothing saved anyway */ }
    store = { shared: {}, prompts: {} };
    store.prompts[spec.id] = {};
    wipeForm();
    savedStatus.textContent = "Cleared. Everything you typed on this site is erased from this device.";
  });

  render();
  if (memoryOnly) {
    savedStatus.textContent = "This browser won't let us save, so your answers will be gone when you close the page.";
  }
})();
