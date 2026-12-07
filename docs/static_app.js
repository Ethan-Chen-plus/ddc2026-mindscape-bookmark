/* 心境书签 · 纯静态线上体验版交互逻辑（零后端，GitHub Pages 直接运行） */
"use strict";

(function () {
  const DATA = window.QUIZ_STATIC;
  if (!DATA) return;

  const $ = (s) => document.querySelector(s);
  const TAGS = ["甲", "乙", "丙", "丁"];
  const SEAL_BY_NAME = Object.fromEntries(DATA.SEAL_INFO.map((s) => [s.name, s]));
  const themeCounter = {};

  const S = {
    theme: null,
    set: null,
    qi: 0,
    answers: [],
    layers: { sky: null, plant: null, creature: null, ground: null },
    elems: { sky: null, plant: null, creature: null, ground: null },
    chosenSeal: null,
    busy: false,
    voice: true,
    music: true,
    replay: null,
    curAudio: null,
  };

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function show(id) {
    document.querySelectorAll(".screen").forEach((el) => {
      el.classList.toggle("active", el.id === id);
    });
    const active = $("#" + id);
    if (active) active.scrollTop = 0;
  }

  /* ---------------- 音频与语音 ---------------- */
  let _speakSeq = 0;
  function stopSpeech() {
    _speakSeq += 1;
    try {
      if (S.curAudio) {
        S.curAudio.pause();
        S.curAudio = null;
      }
    } catch (_) {}
    try {
      if ("speechSynthesis" in window) speechSynthesis.cancel();
    } catch (_) {}
  }

  function speak(text, audioUrl) {
    const clean = (text || "").trim();
    const est = Math.max(1200, clean.length * 190);
    if (!S.voice) return sleep(Math.min(est, 450));
    stopSpeech();
    const seq = _speakSeq;
    const resolved = audioUrl || (window.AUDIO_MAP && window.AUDIO_MAP[clean]) || null;
    return new Promise((resolve) => {
      let done = false;
      if (window.BGM && S.music) BGM.duck(true);
      const finish = () => {
        if (!done) {
          done = true;
          if (window.BGM) BGM.duck(false);
          resolve();
        }
      };
      setTimeout(finish, est + 2500);
      if (resolved) {
        const a = new Audio(resolved);
        S.curAudio = a;
        a.onended = finish;
        a.onerror = () => setTimeout(finish, 400);
        a.play().catch(() => finish());
        return;
      }
      if (!("speechSynthesis" in window)) {
        finish();
        return;
      }
      setTimeout(() => {
        if (seq !== _speakSeq) {
          finish();
          return;
        }
        const u = new SpeechSynthesisUtterance(clean.replace(/[「」]/g, ""));
        u.lang = "zh-CN";
        u.rate = 0.96;
        u.onend = finish;
        u.onerror = finish;
        speechSynthesis.speak(u);
      }, 60);
    });
  }

  function kickMusic() {
    if (window.BGM && S.music && !BGM.running) {
      BGM.setVolume(0.45);
      BGM.start();
    }
    syncCtrlUI();
  }
  ["pointerdown", "click"].forEach((ev) =>
    document.addEventListener(ev, kickMusic, { passive: true })
  );

  function syncCtrlUI() {
    const bm = $("#toggle-music");
    const bv = $("#toggle-voice");
    if (bm) bm.classList.toggle("off", !S.music);
    if (bv) bv.classList.toggle("off", !S.voice);
  }

  $("#toggle-music").addEventListener("click", (e) => {
    e.stopPropagation();
    S.music = !S.music;
    if (window.BGM) {
      BGM.setEnabled(S.music);
      if (S.music && !BGM.running) BGM.start();
    }
    syncCtrlUI();
  });

  $("#toggle-voice").addEventListener("click", (e) => {
    e.stopPropagation();
    S.voice = !S.voice;
    if (!S.voice) stopSpeech();
    syncCtrlUI();
  });

  /* ---------------- 墨韵动画 ---------------- */
  function inkText(el, text, perChar = 0.065) {
    const clean = text || "";
    el.innerHTML = "";
    [...clean].forEach((c, i) => {
      const sp = document.createElement("span");
      sp.className = "ch";
      sp.textContent = c;
      sp.style.animationDelay = `${(i * perChar).toFixed(2)}s`;
      el.appendChild(sp);
    });
    return clean.length * perChar * 1000 + 420;
  }

  function inkHit(el, ev) {
    const r = el.getBoundingClientRect();
    const x = (ev && ev.clientX ? ev.clientX : r.left + r.width / 2) - r.left;
    const y = (ev && ev.clientY ? ev.clientY : r.top + r.height / 2) - r.top;
    el.style.setProperty("--x", `${x}px`);
    el.style.setProperty("--y", `${y}px`);
    el.classList.remove("ink-hit");
    void el.offsetWidth;
    el.classList.add("ink-hit");
  }

  /* ---------------- 书签叠层渲染 ---------------- */
  function clearBookmarkLayers() {
    S.layers = { sky: null, plant: null, creature: null, ground: null };
    S.elems = { sky: null, plant: null, creature: null, ground: null };
    document.querySelectorAll(".bm-layer").forEach((img) => {
      img.classList.remove("revealed");
      img.removeAttribute("src");
    });
    const stamp = $("#bm-seal-stamp");
    if (stamp) {
      stamp.classList.remove("stamped");
      stamp.removeAttribute("src");
    }
  }

  function applyLayer(cat, src, elemName) {
    if (!cat || !src) return;
    S.layers[cat] = src;
    S.elems[cat] = elemName;
    document.querySelectorAll(`.bm-layer[data-cat="${cat}"]`).forEach((img) => {
      img.classList.remove("revealed");
      img.onload = () => requestAnimationFrame(() => img.classList.add("revealed"));
      img.src = src;
    });
    const catLabel = DATA.CAT_ZH[cat] || cat;
    $("#robot-quiz").innerHTML = `<span class="dot"></span>落墨${catLabel}：${elemName}`;
  }

  function applySealStamp(sealObj) {
    if (!sealObj) return;
    S.chosenSeal = sealObj;
    const stamp = $("#bm-seal-stamp");
    if (stamp) {
      stamp.classList.remove("stamped");
      stamp.onload = () => requestAnimationFrame(() => stamp.classList.add("stamped"));
      stamp.src = sealObj.file;
      stamp.alt = sealObj.name;
    }
    const noteSeal = $("#note-seal");
    if (noteSeal) {
      noteSeal.innerHTML = `<img class="seal-real" src="${sealObj.file}" alt="${sealObj.name}">`;
    }
    $("#note-rec").textContent = `已落印「${sealObj.name}」——${sealObj.wish}。`;
    $("#note-closing").textContent = `${sealObj.who}。`;
    document.querySelectorAll(".seal-chip").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.seal === sealObj.name);
    });
  }

  /* ---------------- 首页 -> 开场题 ---------------- */
  $("#btn-start").addEventListener("click", () => {
    if (S.busy) return;
    kickMusic();
    runEntry();
  });

  async function runEntry() {
    S.busy = true;
    clearBookmarkLayers();
    show("entry");
    const entry = DATA.ENTRY;
    const wrap = $("#entry-words");
    wrap.innerHTML = "";
    entry.options.forEach((o, i) => {
      const b = document.createElement("button");
      b.className = "word";
      b.innerHTML = `<b>${o.word}</b><small>${o.sub}</small>`;
      b.addEventListener("click", (ev) => chooseTheme(o.theme, b, ev));
      wrap.appendChild(b);
    });
    $("#entry .replay").classList.remove("show");
    S.replay = () => speak(entry.q, entry.audio);
    await sleep(180);
    inkText($("#entry-q"), entry.q, 0.075);
    speak(entry.q, entry.audio);
    [...wrap.children].forEach((b, i) =>
      setTimeout(() => b.classList.add("show"), 160 + i * 95)
    );
    $("#entry .replay").classList.add("show");
    S.busy = false;
  }

  async function chooseTheme(theme, el, ev) {
    if (S.busy) return;
    S.busy = true;
    stopSpeech();
    inkHit(el, ev);
    el.classList.add("chosen");
    const sets = DATA.SETS[theme];
    const idx = (themeCounter[theme] || 0) % sets.length;
    themeCounter[theme] = idx + 1;

    S.theme = theme;
    S.set = sets[idx];
    S.qi = 0;
    S.answers = [];

    await sleep(320);
    $("#theme-tag").textContent = `${theme} · ${S.set.title}`;
    $("#dots").innerHTML = S.set.questions.map(() => "<i></i>").join("");
    $("#robot-quiz").innerHTML = '<span class="dot"></span>正在润笔，等你的答案';
    show("quiz");
    await sleep(180);
    $("#intro").style.opacity = 1;
    inkText($("#intro"), S.set.intro, 0.055);
    await sleep(360);
    runQuestion();
  }

  /* ---------------- 答题流程 ---------------- */
  async function runQuestion() {
    const q = S.set.questions[S.qi];
    S.busy = true;
    [...$("#dots").children].forEach((d, i) => {
      d.className = i < S.qi ? "done" : i === S.qi ? "now" : "";
    });
    const box = $("#options");
    box.innerHTML = "";
    q.options.forEach((opt, i) => {
      const b = document.createElement("button");
      b.className = "opt";
      b.innerHTML = `<span class="tag">${TAGS[i]}</span><span>${opt.text}</span>`;
      b.addEventListener("click", (ev) => answer(i, b, ev));
      box.appendChild(b);
    });
    $("#quiz .replay").classList.remove("show");
    S.replay = () => speak(q.q, q.audio);
    inkText($("#q-text"), q.q, 0.055);
    speak(q.q, q.audio);
    [...box.children].forEach((b, i) =>
      setTimeout(() => b.classList.add("show"), 140 + i * 75)
    );
    $("#quiz .replay").classList.add("show");
    S.busy = false;
  }

  async function answer(i, el, ev) {
    if (S.busy) return;
    S.busy = true;
    stopSpeech();
    inkHit(el, ev);
    el.classList.add("chosen");
    [...$("#options").children].forEach((b) => {
      if (b !== el) b.style.opacity = 0.35;
    });

    const q = S.set.questions[S.qi];
    const opt = q.options[i];
    S.answers.push(i);
    if (q.draw && opt.layer) {
      applyLayer(q.draw, opt.layer, opt.elem);
    } else {
      $("#robot-quiz").innerHTML = '<span class="dot"></span>记下这一刻的心境……';
    }

    await sleep(480);
    S.qi += 1;
    if (S.qi < S.set.questions.length) {
      $("#intro").style.opacity = 0;
      runQuestion();
    } else {
      goFinish();
    }
  }

  /* ---------------- 成画与心理诗笺 ---------------- */
  function buildSealBar() {
    const bar = $("#seal-bar");
    bar.innerHTML = "";
    DATA.SEAL_INFO.forEach((seal) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "seal-chip";
      btn.dataset.seal = seal.name;
      btn.title = `${seal.name}：${seal.wish}`;
      btn.innerHTML = `<img src="${seal.file}" alt="${seal.name}"><span>${seal.name}</span>`;
      btn.addEventListener("click", () => applySealStamp(seal));
      bar.appendChild(btn);
    });
  }

  async function goFinish() {
    $("#note-wait").classList.remove("hidden");
    $("#note-body").classList.add("hidden");
    show("finish");
    speak("谢谢你。机器人正在为你作画，也在为你写一张小便签。", DATA.FINISH_AUDIO);

    // Find ★ key question answer (0..3) and chosen plant
    let keyAns = 3;
    S.set.questions.forEach((q, idx) => {
      if (q.key && S.answers[idx] !== undefined) keyAns = S.answers[idx];
    });
    const plant = S.elems.plant || "竹";
    const keyMap = DATA.NOTE_LIB[String(keyAns % 4)] || DATA.NOTE_LIB["3"];
    const note = keyMap[plant] || keyMap["竹"];
    const recSeal = SEAL_BY_NAME[note.seal] || DATA.SEAL_INFO[0];

    await sleep(850);
    $("#note-theme").textContent = `【${S.theme} · ${S.set.title}】`;
    $("#note-review").textContent = note.review;
    $("#note-poem").innerHTML = note.poem.map((l) => `<span>${l}</span>`).join("");
    buildSealBar();
    applySealStamp(recSeal);
    $("#note-rec").textContent = `推荐你盖上「${recSeal.name}」——${note.rec}。`;
    $("#note-closing").textContent = DATA.CLOSING;

    $("#note-wait").classList.add("hidden");
    $("#note-body").classList.remove("hidden");
    S.busy = false;
  }

  /* ---------------- 合成并下载专属书签 PNG ---------------- */
  function loadImage(src) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = reject;
      img.src = src;
    });
  }

  $("#btn-save").addEventListener("click", async () => {
    const btn = $("#btn-save");
    btn.disabled = true;
    const orig = btn.textContent;
    btn.textContent = "正在合成…";
    try {
      const W = 654;
      const H = 2076;
      const cv = document.createElement("canvas");
      cv.width = W;
      cv.height = H;
      const ctx = cv.getContext("2d");

      // 1. Rice paper background
      const paper = await loadImage("layers/paper.jpg");
      ctx.drawImage(paper, 0, 0, W, H);

      // 2. Ink layers in natural painter order
      for (const cat of ["sky", "plant", "creature", "ground"]) {
        if (S.layers[cat]) {
          const im = await loadImage(S.layers[cat]);
          ctx.drawImage(im, 0, 0, W, H);
        }
      }

      // 3. Carved red seal with multiply blend
      if (S.chosenSeal && S.chosenSeal.file) {
        const sealIm = await loadImage(S.chosenSeal.file);
        const maxW = W * 0.22;
        const maxH = H * 0.1;
        const scale = Math.min(maxW / sealIm.width, maxH / sealIm.height);
        const sw = sealIm.width * scale;
        const sh = sealIm.height * scale;
        ctx.save();
        ctx.globalCompositeOperation = "multiply";
        ctx.globalAlpha = 0.92;
        ctx.drawImage(sealIm, W * 0.11, H * 0.53, sw, sh);
        ctx.restore();
      }

      // Subtle watermark at very bottom margin
      ctx.save();
      ctx.fillStyle = "rgba(107, 90, 74, 0.55)";
      ctx.font = '20px "STKaiti", "KaiTi", serif';
      ctx.textAlign = "center";
      ctx.fillText("心境书签 · DDC 2026 Embodied+", W / 2, H - 30);
      ctx.restore();

      const link = document.createElement("a");
      const sealTag = S.chosenSeal ? S.chosenSeal.name : "闲章";
      link.download = `心境书签_${S.theme || "墨韵"}_${sealTag}.png`;
      link.href = cv.toDataURL("image/png");
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      console.error("Export failed:", err);
      alert("导出失败，请长按书签图片保存或稍后重试。");
    } finally {
      btn.textContent = orig;
      btn.disabled = false;
    }
  });

  $("#btn-replay").addEventListener("click", () => {
    stopSpeech();
    clearBookmarkLayers();
    show("idle");
  });

  document.querySelectorAll(".replay").forEach((b) =>
    b.addEventListener("click", () => {
      if (S.replay) S.replay();
    })
  );

  syncCtrlUI();
})();
