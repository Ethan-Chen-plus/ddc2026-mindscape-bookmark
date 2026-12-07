/* 心境書籤 · 平板端 */
"use strict";

const $ = (s) => document.querySelector(s);
const S2 = (x) => (window.toSimp ? window.toSimp(x) : x);
const SEAL_MAP = {
  "青云直上": "qingyun", "开卷": "kaijuan", "厚德载物": "houde", "藏巧于拙": "cangqiao",
  "随缘": "suiyuan", "喜乐": "xile", "如愿": "ruyuan", "学无止境": "xuewu",
  "福": "fu", "财": "cai", "寿": "shou", "福猫": "fumao",
};
const TAGS = ["甲", "乙", "丙", "丁"];
const NUM = ["一", "二", "三", "四", "五", "六", "七", "八"];
const S = { session: null, set: null, theme: null, qi: 0, busy: false, voice: true, poll: null, lastDone: -1,
            replay: null, finished: false, settings: { music: true, music_vol: 0.5, voice: true } };
const MUTED = new URLSearchParams(location.search).has("mute");

/** 套用服務端設置（平板面板和 /staff 頁都能改，兩邊保持同步）。 */
function applySettings(st) {
  if (!st) return;
  S.settings = st;
  S.voice = st.voice && !MUTED;
  if (window.BGM) { BGM.setEnabled(st.music && !MUTED); BGM.setVolume(st.music_vol); }
  const v = $("#btn-voice"), m = $("#btn-music"), vol = $("#vol-label");
  if (v) v.textContent = `朗读：${st.voice ? "开" : "关"}`;
  if (m) m.textContent = `音乐：${st.music ? "开" : "关"}`;
  if (vol) vol.textContent = `音量 ${Math.round(st.music_vol * 100)}%`;
}

/* 第一次触碰屏幕时启动背景音乐（已运行后不再重复触发，避免音频卡顿） */
const kickMusic = () => {
  if (window.BGM && !MUTED && S.settings.music && !BGM.running) BGM.start();
  updateMusicIcon();
};
["pointerdown", "click"].forEach((e) => document.addEventListener(e, kickMusic, { passive: true }));

function updateMusicIcon() {
  const el = $("#music-ic");
  if (!el || !window.BGM) return;
  const on = BGM.running && S.settings.music && !MUTED;
  el.classList.toggle("on", on);
  el.querySelector("span").textContent = !S.settings.music ? "音乐已关闭" : on ? "" : "点一下屏幕，开始播放音乐";
}
setInterval(updateMusicIcon, 1500);

/* 遠程熱重載：每 5 秒檢查一次 ui_ver.txt，服務端更新版本號時平板自動刷新 */
let _uiVer = null;
setInterval(async () => {
  try {
    const v = (await (await fetch(`/ui_ver.txt?_=${Date.now()}`, { cache: "no-store" })).text()).trim();
    if (_uiVer === null) _uiVer = v;
    else if (v && v !== _uiVer) location.reload();
  } catch {}
}, 5000);

/* ---------------- 工具 ---------------- */
async function api(path, body) {
  const r = await fetch(path, body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return r.json();
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function show(id) {
  document.querySelectorAll(".screen").forEach((el) => el.classList.toggle("active", el.id === id));
}

/* ---------------- 朗讀 ---------------- */
let zhVoice = null;
function pickVoice() {
  const vs = speechSynthesis.getVoices() || [];
  zhVoice =
    vs.find((v) => /Xiaoxiao|Yunxi|Xiaoyi/i.test(v.name)) ||
    vs.find((v) => /zh[-_]CN/i.test(v.lang)) ||
    vs.find((v) => /zh[-_]TW/i.test(v.lang)) ||
    vs.find((v) => /zh/i.test(v.lang)) ||
    null;
}
if ("speechSynthesis" in window) { pickVoice(); speechSynthesis.onvoiceschanged = pickVoice; }

let _speakSeq = 0;
function stopSpeech() {
  _speakSeq += 1;
  try { if (S.curAudio) { S.curAudio.pause(); S.curAudio = null; } } catch {}
  try { if ("speechSynthesis" in window) speechSynthesis.cancel(); } catch {}
}

/** 朗读一句话：优先播放预生成的静态神经网络 MP3（零卡顿），找不到才回退浏览器语音。 */
function speak(text, audioUrl) {
  const clean = S2(text || "").trim();
  const est = Math.max(1200, clean.length * 200);
  if (!S.voice) return sleep(Math.min(est, 600));
  stopSpeech();
  const seq = _speakSeq;
  const resolvedUrl = audioUrl || (window.AUDIO_MAP && window.AUDIO_MAP[clean]) || null;
  return new Promise((resolve) => {
    let done = false;
    if (window.BGM) BGM.duck(true);
    const finish = () => { if (!done) { done = true; if (window.BGM) BGM.duck(false); resolve(); } };
    setTimeout(finish, est + 2500);
    if (resolvedUrl) {
      const a = new Audio(resolvedUrl);
      S.curAudio = a;
      a.onended = finish;
      a.onerror = () => setTimeout(finish, est);
      a.play().catch(() => setTimeout(finish, est));
      return;
    }
    if (!("speechSynthesis" in window)) { setTimeout(finish, est); return; }
    setTimeout(() => {
      if (seq !== _speakSeq) { finish(); return; }
      if (!zhVoice) pickVoice();
      const u = new SpeechSynthesisUtterance(clean.replace(/[「」]/g, ""));
      if (zhVoice) u.voice = zhVoice;
      u.lang = zhVoice ? zhVoice.lang : "zh-CN";
      u.rate = 0.96; u.pitch = 1.0; u.volume = 1.0;
      u.onend = finish; u.onerror = () => setTimeout(finish, est);
      speechSynthesis.speak(u);
    }, 70);
  });
}

/** 题目逐字显现 */
function inkText(el, text, perChar = 0.2) {
  const clean = S2(text || "");
  el.innerHTML = "";
  [...clean].forEach((c, i) => {
    const s = document.createElement("span");
    s.className = "ch"; s.textContent = c;
    s.style.animationDelay = `${(i * perChar).toFixed(2)}s`;
    el.appendChild(s);
  });
  return clean.length * perChar * 1000 + 500;
}

/** 讀題 + 逐字顯現，兩者都完成才 resolve。 */
async function present(el, text, audio) {
  const t = inkText(el, text, S.voice ? 0.2 : 0.06);
  await Promise.all([speak(text, audio), sleep(t)]);
}

function inkHit(el, ev) {
  const r = el.getBoundingClientRect();
  el.style.setProperty("--x", `${(ev.clientX || r.left + r.width / 2) - r.left}px`);
  el.style.setProperty("--y", `${(ev.clientY || r.top + r.height / 2) - r.top}px`);
  el.classList.remove("ink-hit"); void el.offsetWidth; el.classList.add("ink-hit");
}

/* ---------------- 首頁 ---------------- */
$("#btn-start").addEventListener("click", async () => {
  if (S.busy) return;
  S.busy = true;
  if ("speechSynthesis" in window && !zhVoice) pickVoice();
  const r = await api("/api/start", {});
  if (!r.ok) { S.busy = false; refreshIdle(); return; }
  S.session = r.session; S.finished = false; S.lastDone = -1;
  runEntry(r.entry);
});

async function refreshIdle() {
  const st = await api("/api/status");
  applySettings(st.settings);
  const busy = st.robot.state !== "idle";
  $("#btn-start").disabled = busy;
  $("#idle-busy").classList.toggle("hidden", !busy);
}

/* ---------------- 開場題 ---------------- */
async function runEntry(entry) {
  show("entry");
  const wrap = $("#entry-words");
  wrap.innerHTML = "";
  entry.options.forEach((o, i) => {
    const b = document.createElement("button");
    b.className = "word";
    b.innerHTML = `<b>${S2(o.word)}</b><small>${S2(o.sub)}</small>`;
    b.addEventListener("click", (ev) => chooseTheme(i, b, ev));
    wrap.appendChild(b);
  });
  $("#entry .replay").classList.remove("show");
  S.replay = () => speak(entry.q, entry.audio);
  S.busy = true;
  await sleep(200);
  inkText($("#entry-q"), entry.q, 0.08);
  speak(entry.q, entry.audio);
  [...wrap.children].forEach((b, i) => setTimeout(() => b.classList.add("show"), 180 + i * 100));
  $("#entry .replay").classList.add("show");
  S.busy = false;
}

async function chooseTheme(i, el, ev) {
  if (S.busy) return;
  S.busy = true;
  stopSpeech();
  inkHit(el, ev); el.classList.add("chosen");
  const r = await api("/api/theme", { index: i });
  await sleep(350);
  S.set = r.set; S.theme = r.theme; S.qi = 0; S.lastDone = -1;
  $("#theme-tag").textContent = S2(`${r.theme} · ${r.set.title}`);
  $("#dots").innerHTML = r.set.questions.map(() => "<i></i>").join("");
  const initPreview = `/api/preview.jpg?v=init-${Date.now()}`;
  $("#preview-quiz").src = initPreview;
  $("#preview-finish").src = initPreview;
  show("quiz");
  startPolling();
  await sleep(200);
  $("#intro").textContent = ""; $("#intro").style.opacity = 1;
  inkText($("#intro"), r.set.intro, 0.06);
  await sleep(400);
  runQuestion();
}

/* ---------------- 答題 ---------------- */
async function runQuestion() {
  const q = S.set.questions[S.qi];
  S.busy = true;
  [...$("#dots").children].forEach((d, i) => { d.className = i < S.qi ? "done" : i === S.qi ? "now" : ""; });
  const box = $("#options");
  box.innerHTML = "";
  q.options.forEach((t, i) => {
    const b = document.createElement("button");
    b.className = "opt";
    b.innerHTML = `<span class="tag">${TAGS[i]}</span><span>${S2(t)}</span>`;
    b.addEventListener("click", (ev) => answer(i, b, ev));
    box.appendChild(b);
  });
  $("#quiz .replay").classList.remove("show");
  S.replay = () => speak(q.q, q.audio);
  inkText($("#q-text"), q.q, 0.06);
  speak(q.q, q.audio);
  [...box.children].forEach((b, i) => setTimeout(() => b.classList.add("show"), 150 + i * 80));
  $("#quiz .replay").classList.add("show");
  S.busy = false;
}

async function answer(i, el, ev) {
  if (S.busy) return;
  S.busy = true;
  stopSpeech();
  inkHit(el, ev); el.classList.add("chosen");
  [...$("#options").children].forEach((b) => { if (b !== el) b.style.opacity = 0.35; });
  api("/api/answer", { q: S.qi, option: i });
  await sleep(450);
  S.qi += 1;
  if (S.qi < S.set.questions.length) {
    $("#intro").style.opacity = 0;
    runQuestion();
  } else {
    goFinish();
  }
}

/* ---------------- 作画中 / 便签 ---------------- */
function goFinish() {
  S.finished = true;
  $("#note-wait").classList.remove("hidden");
  $("#note-body").classList.add("hidden");
  show("finish");
  speak("谢谢你。机器人正在为你作画，也在为你写一张小便签。");
}

function renderSeal(el, name) {
  const canon = S2(name || "").trim();
  const slug = SEAL_MAP[canon];
  if (slug) {
    el.className = "seal has-img";
    el.innerHTML = `<img class="seal-real" src="seals/${slug}.png?v=6" alt="${canon}">`;
    return;
  }
  el.className = "seal" + (canon.length === 2 ? " c2" : canon.length >= 4 ? " c4" : "");
  el.innerHTML = canon.length >= 4 ? [...canon].map((c) => `<span>${c}</span>`).join("") : canon;
}

function showNote(n) {
  const themeS = S2(n.theme || "");
  const reviewS = S2(n["評語"] || n["评语"] || "");
  const poemS = (n["詩"] || n["诗"] || []).map((l) => S2(l));
  const sealS = S2(n["印章"] || "");
  const recS = S2(n["推薦理由"] || n["推荐理由"] || "");
  const closingS = S2(n.closing || "");
  $("#note-theme").textContent = `【${themeS}】`;
  $("#note-review").textContent = reviewS;
  $("#note-poem").innerHTML = poemS.map((l) => `<span>${l}</span>`).join("");
  renderSeal($("#note-seal"), sealS);
  $("#note-rec").textContent = `推荐你盖上「${sealS}」——${recS}。`;
  $("#note-closing").textContent = closingS;
  $("#note-wait").classList.add("hidden");
  $("#note-body").classList.remove("hidden");
}

/* ---------------- 机器人状态轮询 ---------------- */
function robotText(r) {
  if (r.paused) return "已暂停";
  switch (r.state) {
    case "idle": return '<span class="dot"></span>正在润笔，等你的答案';
    case "washing": return '<span class="dot wash"></span>洗笔、换颜色……';
    case "painting": return r.element ? `<span class="dot"></span>正在画：${S2(r.element)}（${S2(r.paint || "")}）` : '<span class="dot"></span>正在作画';
    case "done": return "画好了！请稍候，工作人员会为你取下书签。";
    case "stopped": return "已停止";
    default: return "";
  }
}

function startPolling() {
  clearInterval(S.poll);
  S.poll = setInterval(tick, 1000);
  tick();
}

let noteShown = false;
async function tick() {
  let st;
  try { st = await api("/api/status"); } catch (e) { return; }
  const r = st.robot;
  applySettings(st.settings);
  if (r.done !== S.lastDone) {
    S.lastDone = r.done;
    const url = `/api/preview.jpg?v=${r.done}-${Date.now() % 100000}`;
    $("#preview-quiz").src = url; $("#preview-finish").src = url;
  }
  const txt = robotText(r);
  $("#robot-quiz").innerHTML = txt; $("#robot-finish").innerHTML = txt;
  $("#bar").style.width = r.total ? `${Math.min(100, (100 * r.done) / r.total)}%` : "0%";
  $("#staff-state").textContent =
    `机器人：${r.state}${r.paused ? "（暂停）" : ""}  ${r.done}/${r.total} 笔\n` +
    `元素：${r.category || "-"} ${S2(r.element || "")}  颜料：${S2(r.paint || "-")}\n` +
    `观众：${st.session ? `${S2(st.session.theme || "选主题中")}，已答 ${st.session.answered} 题` : "无"}\n` +
    `便签：${st.session && st.session.note ? `已生成（${S2(st.session.note.source || "")}）` : "—"}`;
  if (S.finished && st.session && st.session.note && !noteShown) { noteShown = true; showNote(st.session.note); }
  if (S.finished && st.session && !st.session.note && noteShown) { noteShown = false;
    $("#note-wait").classList.remove("hidden"); $("#note-body").classList.add("hidden"); }
  // 工作人員按了「已擦筆」或「重置」→ 回首頁
  if (!st.session && S.session) backHome();
  if (!S.session) refreshIdle();
}

function backHome() {
  S.session = null; S.set = null; S.finished = false; S.busy = false; noteShown = false;
  speechSynthesis && speechSynthesis.cancel();
  show("idle");
  refreshIdle();
}

/* ---------------- 再聽一次 ---------------- */
document.querySelectorAll(".replay").forEach((b) =>
  b.addEventListener("click", () => { if (S.replay) S.replay(); }));

/* ---------------- 工作人員面板 ---------------- */
let pressT = null, tapCount = 0, tapResetT = null;
const hot = $("#staff-hot");
hot.addEventListener("contextmenu", (e) => e.preventDefault());
hot.addEventListener("pointerdown", () => {
  clearTimeout(pressT);
  pressT = setTimeout(() => $("#staff").classList.remove("hidden"), 1200);
  tapCount += 1;
  clearTimeout(tapResetT);
  tapResetT = setTimeout(() => { tapCount = 0; }, 1600);
  if (tapCount >= 4) { tapCount = 0; clearTimeout(pressT); $("#staff").classList.remove("hidden"); }
});
["pointerup", "pointerleave", "pointercancel"].forEach((e) => hot.addEventListener(e, () => clearTimeout(pressT)));
document.addEventListener("keydown", (e) => { if (e.key === "s" || e.key === "S") $("#staff").classList.toggle("hidden"); });
document.querySelectorAll("#staff [data-act]").forEach((b) => b.addEventListener("click", async () => {
  const act = b.dataset.act;
  if (act === "close") { $("#staff").classList.add("hidden"); return; }
  if (act === "reload") { location.reload(); return; }
  if (act === "voice") { const r = await api("/api/settings", { voice: !S.settings.voice }); applySettings(r.settings); return; }
  if (act === "music") { const r = await api("/api/settings", { music: !S.settings.music }); applySettings(r.settings); return; }
  if (act === "vol-" || act === "vol+") {
    const v = S.settings.music_vol + (act === "vol+" ? 0.1 : -0.1);
    const r = await api("/api/settings", { music_vol: Math.round(v * 10) / 10 }); applySettings(r.settings); return;
  }
  if (act === "stop" && !confirm("確定急停？")) return;
  await api("/api/staff", { action: act });
  if (act === "wiped" || act === "reset") { $("#staff").classList.add("hidden"); backHome(); }
  tick();
}));

/* ---------------- 自動演示（測試 / 排練用）：?auto=主題序號,答案1,答案2,…  例如 ?auto=2,1,0,3,2,1,0 ---------------- */
async function autoplay(spec) {
  const [t, ...ans] = spec.split(",").map(Number);
  S.voice = false;
  await sleep(600);
  $("#btn-start").click();
  await sleep(2600);
  const words = [...document.querySelectorAll(".word")];
  words[t].dispatchEvent(new MouseEvent("click", { clientX: 0, clientY: 0 }));
  for (const a of ans) {
    while (S.busy || !S.set) await sleep(150);
    await sleep(500);
    const opts = [...document.querySelectorAll(".opt")];
    opts[a].click();
    await sleep(300);
  }
}

/* ---------------- 啟動 ---------------- */
const params = new URLSearchParams(location.search);
if (MUTED) S.voice = false;
if (params.get("auto")) autoplay(params.get("auto"));
refreshIdle();
setInterval(() => { if (!S.session) refreshIdle(); }, 3000);
