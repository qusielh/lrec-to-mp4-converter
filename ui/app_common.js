/* L2M - shared UI core.
   File list, conversion controls, log, events and the boot handshake. */
"use strict";

/* ---------- i18n ---------- */
/* Common strings. `app.js` merges the app-specific keys into I18N. */
const I18N = { en: {}, ar: {} };

function mergeI18n(dict) {
  ["en", "ar"].forEach(function (lang) {
    const src = dict[lang] || {};
    for (const k in src) I18N[lang][k] = src[k];
  });
}

mergeI18n({
  en: {
    recordings: "Recordings",
    rechor: "name \u2192 saved as .mp4",
    add: "+  Add files",
    clear: "Clear",
    convert: "Convert to MP4",
    stop: "Stop",
    openfolder: "Open folder",
    outputfolder: "Change output folder",
    minimize: "Minimize",
    close: "Close",
    outputname: "Output file name",
    remove: "Remove",
    activity: "Activity",
    stages: "Conversion stages",
    "stage.read": "Read",
    "stage.render": "Frames",
    "stage.audio": "Audio",
    "stage.encode": "Encode",
    "log.empty": "Stage details appear here while L2M works.",
    empty: "No recordings yet. Click \u201c+ Add files\u201d to begin.",
    "st.starting": "Starting",
    "st.converting": "Converting {i} of {n}",
    "st.stopping": "Stopping",
    "st.stopped": "Stopped",
    "st.alldone": "All done",
    "working": "Working",
    "loading": "Loading",
    "boot.error": "Could not start L2M. Please close this window and open the app again.",
    "toast.nofiles": "Add at least one .lrec file first",
    "toast.stopped": "Stopped",
    "toast.failed": "{ok} converted, {fail} failed \u2014 see log",
    "toast.done": "{ok} file(s) converted",
    "toast.output": "Output folder changed"
  },
  ar: {
    "recordings": "التسجيلات",
    "rechor": "اسم الملف → يُحفظ بصيغة .mp4",
    "add": "+  إضافة ملفات",
    "clear": "مسح",
    "convert": "تحويل إلى MP4",
    "stop": "إيقاف",
    "openfolder": "فتح المجلد",
    "outputfolder": "تغيير مجلد الإخراج",
    "minimize": "تصغير",
    "close": "إغلاق",
    "outputname": "اسم ملف الإخراج",
    "remove": "إزالة",
    "activity": "النشاط",
    "stages": "مراحل التحويل",
    "stage.read": "قراءة",
    "stage.render": "الإطارات",
    "stage.audio": "الصوت",
    "stage.encode": "الترميز",
    "log.empty": "تظهر تفاصيل المراحل هنا أثناء العمل.",
    "empty": "لا توجد تسجيلات بعد. اضغط «إضافة ملفات» للبدء.",
    "st.starting": "جارٍ البدء",
    "st.converting": "جارٍ تحويل {i} من {n}",
    "st.stopping": "جارٍ الإيقاف",
    "st.stopped": "تم الإيقاف",
    "st.alldone": "انتهى الكل",
    "working": "جارٍ التحقق…",
    "loading": "جارٍ التحميل",
    "boot.error": "تعذر تشغيل L2M. أغلق النافذة وافتح التطبيق من جديد.",
    "toast.nofiles": "أضف ملف .lrec واحدًا على الأقل",
    "toast.stopped": "تم الإيقاف",
    "toast.failed": "نجح {ok} وفشل {fail} — راجع السجل",
    "toast.done": "تم تحويل {ok} من الملفات",
    "toast.output": "تم تغيير مجلد الإخراج"
  }
});

/* ---------- state ---------- */
const state = {
  lang: "ar",
  files: [],
  busy: false,
  outDir: "",
  status: null,
  marks: {}
};

const $ = function (id) { return document.getElementById(id); };

function t(key, params) {
  var dict = I18N[state.lang] || I18N.en;
  var s = (key in dict) ? dict[key] : (I18N.en[key] !== undefined ? I18N.en[key] : key);
  if (params) {
    for (var k in params) s = s.split("{" + k + "}").join(params[k]);
  }
  return s;
}

function updateOutputButton() {
  var bo = $("btn-output");
  if (!bo) return;
  var label = t("outputfolder");
  bo.setAttribute("aria-label", label);
  bo.title = state.outDir || label;
}

/* The status is kept as a key + parameters, not as finished text, so
   switching language mid-conversion re-renders it in the new language. */
function applyStatus() {
  var el = $("status");
  if (!el) return;
  var key = state.status ? state.status.key : "";
  el.textContent = key ? t(key, state.status.params) : "";
  /* CSS colors the status by state (done, working) through this key. */
  if (key) el.dataset.key = key;
  else delete el.dataset.key;
}
function setStatus(key, params) {
  state.status = key ? { key: key, params: params || {} } : null;
  applyStatus();
}

/* ---------- api bridge ---------- */
async function apiCall(name) {
  var args = Array.prototype.slice.call(arguments, 1);
  if (!window.pywebview || !window.pywebview.api) return null;
  try {
    return await window.pywebview.api[name].apply(window.pywebview.api, args);
  } catch (e) {
    return null;
  }
}

/* ---------- rendering ---------- */
function applyLang() {
  document.documentElement.lang = state.lang;
  document.documentElement.dir = "ltr";
  document.querySelectorAll("[data-i18n]").forEach(function (el) {
    el.textContent = t(el.getAttribute("data-i18n"));
  });
  document.querySelectorAll("[data-i18n-title]").forEach(function (el) {
    var label = t(el.getAttribute("data-i18n-title"));
    el.title = label;
    el.setAttribute("aria-label", label);
  });
  var sub = $("subtitle");
  if (sub) sub.textContent = t("subtitle");
  var bl = $("btn-lang");
  if (bl) bl.textContent = state.lang === "ar" ? "English" : "العربية";
  var ba = $("btn-add");
  if (ba) ba.textContent = t("add");
  var stagesEl = $("stages");
  if (stagesEl) stagesEl.setAttribute("aria-label", t("stages"));
  var logEl = $("log");
  if (logEl) logEl.setAttribute("data-empty", t("log.empty"));
  updateOutputButton();
  applyStatus();
  applyToast();
  updateDynamic();
  renderFiles();
}

function updateDynamic() {
  var sp = $("splash-text");
  if (sp) sp.textContent = t("loading");
}

function renderFiles() {
  var list = $("list");
  if (!list) return;
  list.textContent = "";
  if (!state.files.length) {
    var d = document.createElement("div");
    d.className = "empty";
    /* A quiet recording-frame mark gives the empty list a focal point. */
    var icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    icon.setAttribute("viewBox", "0 0 24 24");
    icon.setAttribute("fill", "none");
    icon.setAttribute("stroke", "currentColor");
    icon.setAttribute("stroke-width", "1.6");
    icon.setAttribute("stroke-linecap", "round");
    icon.setAttribute("stroke-linejoin", "round");
    icon.setAttribute("aria-hidden", "true");
    var frame = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    frame.setAttribute("x", "3");
    frame.setAttribute("y", "5");
    frame.setAttribute("width", "18");
    frame.setAttribute("height", "14");
    frame.setAttribute("rx", "3");
    var play = document.createElementNS("http://www.w3.org/2000/svg", "path");
    play.setAttribute("d", "M10 9.2v5.6l4.6-2.8L10 9.2Z");
    play.setAttribute("fill", "currentColor");
    play.setAttribute("stroke", "none");
    icon.appendChild(frame);
    icon.appendChild(play);
    var label = document.createElement("span");
    label.className = "empty-text";
    label.textContent = t("empty");
    d.appendChild(icon);
    d.appendChild(label);
    list.appendChild(d);
    return;
  }
  state.files.forEach(function (name, i) {
    var row = document.createElement("div");
    row.className = "row";
    row.dataset.index = String(i);
    if (state.marks[i]) row.classList.add("is-" + state.marks[i]);

    var dot = document.createElement("span");
    dot.className = "dot" + (state.marks[i] ? " " + state.marks[i] : "");
    dot.dataset.role = "dot";
    dot.setAttribute("aria-hidden", "true");

    var input = document.createElement("input");
    input.type = "text";
    input.value = name;
    input.spellcheck = false;
    input.setAttribute("aria-label", t("outputname"));
    input.addEventListener("change", function () { onRename(i, input); });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter") { input.blur(); }
    });

    var ext = document.createElement("span");
    ext.className = "suffix";
    ext.textContent = ".mp4";

    var rm = document.createElement("button");
    rm.className = "rm";
    rm.type = "button";
    rm.textContent = "\u2715";
    rm.title = t("remove");
    rm.setAttribute("aria-label", t("remove"));
    rm.addEventListener("click", function () { onRemove(i); });

    row.appendChild(dot);
    row.appendChild(input);
    row.appendChild(ext);
    row.appendChild(rm);
    list.appendChild(row);
  });
  if (state.busy) {
    document.querySelectorAll(".row input").forEach(function (i) { i.disabled = true; });
    document.querySelectorAll(".row .rm").forEach(function (b) { b.disabled = true; });
  }
}

function markFile(index, cls) {
  state.marks[index] = cls || "";
  var row = document.querySelector('.row[data-index="' + index + '"]');
  if (!row) return;
  var dot = row.querySelector('[data-role="dot"]');
  if (!dot) return;
  dot.className = "dot";
  void dot.offsetWidth;
  if (cls) dot.classList.add(cls);
  row.classList.remove("is-active", "is-done", "is-fail");
  if (cls) row.classList.add("is-" + cls);
}

function clearMarks() {
  state.marks = {};
  document.querySelectorAll('[data-role="dot"]').forEach(function (d) { d.className = "dot"; });
  document.querySelectorAll("#list .row").forEach(function (r) {
    r.classList.remove("is-active", "is-done", "is-fail");
  });
}

/* ---------- conversion stages ---------- */
/* The log is the engine's single source of truth for progress; mirror its
   phase lines into four pipeline nodes (Read -> Frames -> Audio -> Encode)
   so each run visibly lights up its current stage and leaves done stages
   checked, without adding any new engine calls or language-dependent text. */
const STAGE_ORDER = ["read", "render", "audio", "encode"];
const stageState = { done: {}, active: "", failed: "", halted: "" };

function renderStages() {
  var wrap = $("stages");
  if (!wrap) return;
  STAGE_ORDER.forEach(function (name) {
    var el = wrap.querySelector('.stage[data-stage="' + name + '"]');
    if (!el) return;
    el.classList.toggle("done", !!stageState.done[name]);
    el.classList.toggle("active", stageState.active === name);
    el.classList.toggle("fail", stageState.failed === name);
    el.classList.toggle("halted", stageState.halted === name);
    if (stageState.active === name) el.setAttribute("aria-current", "step");
    else el.removeAttribute("aria-current");
  });
  var links = wrap.querySelectorAll(".stage-link");
  for (var i = 0; i < links.length && i < STAGE_ORDER.length - 1; i++) {
    var here = STAGE_ORDER[i];
    var next = STAGE_ORDER[i + 1];
    var lit = !!stageState.done[here] &&
      (!!stageState.done[next] || stageState.active === next ||
       stageState.failed === next || stageState.halted === next);
    links[i].classList.toggle("lit", lit);
  }
}

function resetStages() {
  stageState.done = {};
  stageState.active = "";
  stageState.failed = "";
  stageState.halted = "";
  renderStages();
}

function activateStage(name) {
  var idx = STAGE_ORDER.indexOf(name);
  if (idx < 0) return;
  if (name === "read") stageState.done = {};
  for (var i = 0; i < idx; i++) stageState.done[STAGE_ORDER[i]] = true;
  stageState.active = name;
  stageState.failed = "";
  stageState.halted = "";
  renderStages();
}

function finishStages() {
  STAGE_ORDER.forEach(function (name) { stageState.done[name] = true; });
  stageState.active = "";
  stageState.failed = "";
  stageState.halted = "";
  renderStages();
}

function failStage() {
  if (stageState.active) {
    stageState.failed = stageState.active;
    stageState.active = "";
    stageState.halted = "";
    renderStages();
  }
}

function haltStage() {
  if (stageState.active) {
    stageState.halted = stageState.active;
    stageState.active = "";
    renderStages();
  }
}

function noteStageFromLog(line) {
  if (/^Reading /.test(line)) { resetStages(); activateStage("read"); }
  else if (/^Saving screen changes/.test(line)) activateStage("render");
  else if (/^Decoding audio/.test(line)) activateStage("audio");
  else if (/^Writing MP4/.test(line)) activateStage("encode");
  else if (/^Done:/.test(line)) finishStages();
  else if (/^ERROR:/.test(line)) failStage();
}

/* ---------- log ---------- */
/* Append one row instead of re-serialising the whole log, and keep the DOM
   bounded across repeated conversions. Each line gets a kind so the console
   can color the phase lines and quiet the indented detail lines. */
const LOG_LIMIT = 400;
function logKind(line) {
  if (/^ERROR:/.test(line)) return "error";
  if (/^Chat log failed:/.test(line)) return "warn";
  if (/^Reading /.test(line)) return "read";
  if (/^Saving screen changes/.test(line)) return "render";
  if (/^  \d+ screen changes/.test(line)) return "detail";
  if (/^Decoding audio/.test(line)) return "audio";
  if (/^Writing MP4/.test(line)) return "encode";
  if (/^Done:/.test(line)) return "done";
  if (/^Chat log:/.test(line)) return "ok";
  if (/^Saved as /.test(line)) return "warn";
  return "info";
}
function appendLog(line) {
  var log = $("log");
  if (!log) return;
  var atBottom = log.scrollTop + log.clientHeight >= log.scrollHeight - 24;
  var row = document.createElement("div");
  row.className = "logline";
  row.dataset.kind = logKind(line);
  row.textContent = line;
  log.appendChild(row);
  while (log.childElementCount > LOG_LIMIT) {
    log.removeChild(log.firstElementChild);
  }
  if (atBottom) log.scrollTop = log.scrollHeight;
  noteStageFromLog(line);
}
function clearLog() {
  var log = $("log");
  if (log) log.textContent = "";
  resetStages();
}

/* ---------- toast ---------- */
/* A toast keeps its key and parameters so a language switch re-renders it. */
let toastTimer = null;
let toastState = null;

function applyToast() {
  var el = $("toast");
  if (!el || !toastState) return;
  el.textContent = toastState.key ? t(toastState.key, toastState.params) : toastState.text;
  el.className = "toast" + (toastState.show ? " show" : "") +
    (toastState.kind ? " " + toastState.kind : "");
}

function showToast(msg, kind, params, key) {
  if (toastTimer) clearTimeout(toastTimer);
  toastState = {
    text: msg || "",
    kind: kind || "",
    params: params || null,
    key: key || "",
    show: true
  };
  applyToast();
  toastTimer = setTimeout(function () {
    toastTimer = null;
    if (toastState) toastState.show = false;
    applyToast();
  }, 4200);
}

/* A new conversion must not show a stale success/failure toast from the
   previous run while it is working or after it is stopped. */
function hideToast() {
  if (toastTimer) {
    clearTimeout(toastTimer);
    toastTimer = null;
  }
  if (toastState) toastState.show = false;
  applyToast();
}

/* ---------- actions ---------- */
function onRename(i, input) {
  if (state.busy) return;
  var val = input.value;
  apiCall("rename_file", i, val).then(function (clean) {
    if (typeof clean === "string") {
      input.value = clean;
      state.files[i] = clean;
    }
  });
}
function onRemove(i) {
  if (state.busy) return;
  apiCall("remove_file", i).then(function (files) {
    if (Array.isArray(files)) {
      state.files = files;
      clearMarks();
      renderFiles();
    }
  });
}
function onAdd() {
  if (state.busy) return;
  apiCall("add_files").then(function (files) {
    if (Array.isArray(files)) {
      state.files = files;
      clearMarks();
      renderFiles();
    }
  });
}
function onClear() {
  if (state.busy) return;
  apiCall("clear_files").then(function () {
    state.files = [];
    renderFiles();
    clearMarks();
  });
}
function onConvert() {
  if (state.busy) return;
  if (!state.files.length) {
    showToast(t("toast.nofiles"), "bad", null, "toast.nofiles");
    return;
  }
  clearMarks();
  apiCall("start").then(function (res) {
    if (res && res.ok) {
      hideToast();
      setBusy(true);
      kickPoll();
      return;
    }
    if (res && res.ok === false) {
      var reason = res.reason || "toast.nofiles";
      if (reason !== "busy") showToast(t(reason), "bad");
    }
  });
}
function onStop() {
  if (state.busy) setStatus("st.stopping");
  apiCall("cancel");
  kickPoll();
}
function onOpenFolder() { apiCall("open_folder"); }
function onChooseOutput() {
  if (state.busy) return;
  apiCall("choose_output_dir").then(function (path) {
    if (typeof path === "string" && path) {
      state.outDir = path;
      updateOutputButton();
      showToast(t("toast.output"), "ok", null, "toast.output");
    }
  });
}
function onOpenGitHub() {
  apiCall("open_github");
}
function onMin() { apiCall("minimize"); }
function onClose() { apiCall("close"); }
function onLang() {
  var next = state.lang === "ar" ? "en" : "ar";
  apiCall("set_lang", next).then(function () {
    state.lang = next;
    applyLang();
    renderFiles();
  });
}

/* ---------- busy / status ---------- */
function setBusy(on) {
  state.busy = !!on;
  document.body.classList.toggle("is-busy", state.busy);
  $("btn-convert").disabled = state.busy;
  $("btn-stop").disabled = !state.busy;
  $("btn-add").disabled = state.busy;
  $("btn-clear").disabled = state.busy;
  $("btn-output").disabled = state.busy;
  document.querySelectorAll(".row input").forEach(function (i) { i.disabled = state.busy; });
  document.querySelectorAll(".row .rm").forEach(function (b) { b.disabled = state.busy; });
}

/* ---------- events from python ---------- */
function handleEvent(ev) {
  if (!ev || !ev.type) return;
  switch (ev.type) {
    case "log": appendLog(ev.line); break;
    case "clear-log": clearLog(); break;
    case "status":
      setStatus(ev.key, ev);
      if (ev.key === "st.stopped") haltStage();
      break;
    case "progress": {
      var f = Math.max(0, Math.min(1, Number(ev.frac) || 0));
      var pct = Math.round(f * 100);
      $("bar").style.width = (f * 100).toFixed(1) + "%";
      $("pct").textContent = f > 0 ? pct + "%" : "";
      $("progress").setAttribute("aria-valuenow", String(pct));
      break;
    }
    case "filetitle": $("filetitle").textContent = ev.text || ""; break;
    case "outdir": {
      state.outDir = ev.path || "";
      updateOutputButton();
      break;
    }
    case "fstate": {
      var cls = ev.state === "active" ? "active" : (ev.state === "done" ? "done" : (ev.state === "fail" ? "fail" : ""));
      markFile(ev.index, cls);
      break;
    }
    case "busy": setBusy(ev.on); break;
    case "toast": {
      var key = ev.key || "";
      showToast(ev.text || (key ? t(key, ev) : ""), ev.kind || "", ev, key);
      break;
    }
    default: break;
  }
}

/* Poll fast only while work is running; an idle window should not wake the
   WebView bridge several times per second. */
var pollTimer = null;
async function poll() {
  if (pollTimer) {
    clearTimeout(pollTimer);
    pollTimer = null;
  }
  var evs = await apiCall("poll_events");
  if (Array.isArray(evs)) evs.forEach(handleEvent);
  schedulePoll(state.busy ? 140 : 700);
}
function schedulePoll(delay) {
  if (pollTimer) clearTimeout(pollTimer);
  pollTimer = setTimeout(poll, delay);
}
function kickPoll() {
  if (booted) schedulePoll(30);
}

/* ---------- boot ---------- */
let booting = false;
let booted = false;

function splashError(msg) {
  var spin = document.querySelector("#splash .spinner");
  if (spin) spin.style.display = "none";
  var box = $("splash-err");
  if (box) { box.textContent = msg; box.hidden = false; }
}

function hideSplash() {
  var s = $("splash");
  if (!s || s.classList.contains("hide")) return;
  s.classList.add("hide");
  setTimeout(function () { s.style.display = "none"; }, 320);
}

function startApp(info) {
  if (info && typeof info === "object") {
    state.lang = info.lang || "ar";
    state.files = Array.isArray(info.files) ? info.files : [];
    state.outDir = typeof info.out_dir === "string" ? info.out_dir : "";
    var version = typeof info.version === "string" ? info.version : "";
    var verEl = $("ver");
    var sepEl = $("footsep");
    if (verEl) verEl.textContent = version ? "v" + version : "";
    if (sepEl) sepEl.hidden = !version;
  }
  applyLang();
  renderFiles();
  setBusy(false);
  requestAnimationFrame(function () {
    requestAnimationFrame(function () { setTimeout(hideSplash, 200); });
  });
  schedulePoll(80);
}

async function boot() {
  if (booted || booting) return;
  booting = true;
  try {
    for (var i = 0; i < 60; i++) {
      var info = await apiCall("boot");
      if (info && typeof info === "object") {
        booted = true;
        startApp(info);
        return;
      }
      await new Promise(function (r) { setTimeout(r, 120); });
    }
    splashError(t("boot.error"));
  } finally {
    booting = false;
  }
}

/* ---------- binding ---------- */
function bind() {
  var dragbar = $("dragbar");
  if (dragbar) {
    /* pywebview owns the drag itself through the ``pywebview-drag-region``
       class: its bundled handler moves the window with SetWindowPos as the
       pointer moves. Do not also start a Win32 move loop -- WebView2 keeps
       mouse capture, so the loop never receives the move events and the
       window freezes under the pointer. */
    dragbar.addEventListener("mousedown", function (ev) {
      if (ev.button !== 0) return;
      document.body.classList.add("dragging");
    });
  }
  window.addEventListener("mouseup", function () {
    document.body.classList.remove("dragging");
  });

  $("btn-github").addEventListener("click", onOpenGitHub);
  $("btn-lang").addEventListener("click", onLang);
  $("btn-min").addEventListener("click", onMin);
  $("btn-close").addEventListener("click", onClose);

  $("btn-add").addEventListener("click", onAdd);
  $("btn-clear").addEventListener("click", onClear);
  $("btn-convert").addEventListener("click", onConvert);
  $("btn-stop").addEventListener("click", onStop);
  $("btn-open").addEventListener("click", onOpenFolder);
  $("btn-output").addEventListener("click", onChooseOutput);
}

window.addEventListener("DOMContentLoaded", function () {
  bind();
  applyLang();
  renderFiles();
  boot();
});
window.addEventListener("pywebviewready", function () { boot(); });
