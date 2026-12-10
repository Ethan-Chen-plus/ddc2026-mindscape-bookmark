/* 心境书签 · 纯静态线上体验版交互逻辑（零后端，GitHub Pages 直接运行）
 * 升级：逐笔 Canvas 水墨运笔渲染 + Isaac Sim 机械臂实景运笔视频同步 + 完整作画回放
 */
"use strict";

(function () {
  const DATA = window.QUIZ_STATIC;
  if (!DATA) return;

  const $ = (s) => document.querySelector(s);
  const TAGS = ["甲", "乙", "丙", "丁"];
  const SEAL_BY_NAME = Object.fromEntries(DATA.SEAL_INFO.map((s) => [s.name, s]));
  const themeCounter = {};

  const CANVAS_W = 327;
  const CANVAS_H = 1038;

  const S = {
    theme: null,
    set: null,
    qi: 0,
    answers: [],
    layers: { sky: null, plant: null, creature: null, ground: null },
    elems: { sky: null, plant: null, creature: null, ground: null },
    drawOrder: [],
    chosenSeal: null,
    busy: false,
    voice: true,
    music: true,
    speed: 1,
    replay: null,
    curAudio: null,
    replayingArm: false,
  };

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function show(id) {
    document.querySelectorAll(".screen").forEach((el) => {
      el.classList.toggle("active", el.id === id);
    });
    const active = $("#" + id);
    if (active) active.scrollTop = 0;
  }

  /* ---------------- 矢量笔迹数据 & Isaac Sim 视频清单 ---------------- */
  let strokesData = null;
  const strokesReady = fetch("strokes_data.json?v=2")
    .then((r) => (r.ok ? r.json() : null))
    .then((d) => {
      if (d && d.elements) {
        strokesData = d;
        prepareStrokeMetrics(d);
      }
      return strokesData;
    })
    .catch(() => null);

  let clipsManifest = null;
  let clipsManifestChecked = false;
  let clipsProbeFailed = false;

  const manifestReady = fetch("clips/clips_manifest.json?v=2")
    .then((r) => (r.ok ? r.json() : null))
    .then((d) => {
      clipsManifestChecked = true;
      if (!d) return null;
      const map = {};
      if (Array.isArray(d)) {
        d.forEach((item) => {
          if (item && item.key) map[item.key] = item;
        });
      } else if (d.clips && typeof d.clips === "object") {
        Object.assign(map, d.clips);
      } else if (typeof d === "object") {
        Object.assign(map, d);
      }
      clipsManifest = map;
      return clipsManifest;
    })
    .catch(() => {
      clipsManifestChecked = true;
      clipsManifest = null;
      return null;
    });

  function prepareStrokeMetrics(data) {
    Object.values(data.elements).forEach((el) => {
      let total = 0;
      el.strokes.forEach((st) => {
        const pts = st.pts || [];
        const cum = [0];
        let len = 0;
        for (let i = 1; i < pts.length; i++) {
          const dx = pts[i][0] - pts[i - 1][0];
          const dy = pts[i][1] - pts[i - 1][1];
          len += Math.hypot(dx, dy);
          cum.push(len);
        }
        // Small rhythmic lift/dip pause between strokes
        const pause = st.d ? 3.2 : 1.0;
        st._start = total;
        st._len = Math.max(0.15, len);
        st._cum = cum;
        st._end = total + st._len;
        total = st._end + pause;
      });
      el._totalDist = Math.max(1, total);
    });
  }

  function layerKeyFromSrc(src) {
    if (!src) return null;
    const m = src.match(/([a-z]+_\d+)\.png$/i);
    return m ? m[1] : null;
  }

  function getClipInfo(key) {
    if (!key) return null;
    if (clipsManifest) {
      const entry = clipsManifest[key];
      if (!entry) return null;
      if (typeof entry === "string") {
        return { url: entry, drawStart: null, drawEnd: null, duration: null };
      }
      return {
        url: entry.file || entry.url || `clips/${key}.mp4`,
        drawStart: typeof entry.draw_start === "number" ? entry.draw_start : null,
        drawEnd: typeof entry.draw_end === "number" ? entry.draw_end : null,
        duration: typeof entry.duration === "number" ? entry.duration : null,
      };
    }
    if (clipsProbeFailed) return null;
    return { url: `clips/${key}.mp4`, drawStart: null, drawEnd: null, duration: null };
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

  /* ---------------- 运笔倍速切换（全局同步） ---------------- */
  let activeVideoEl = null;

  function setSpeed(spd) {
    S.speed = spd;
    document.querySelectorAll(".spd-btn").forEach((btn) => {
      btn.classList.toggle("active", Number(btn.dataset.speed) === spd);
    });
    if (activeVideoEl && !activeVideoEl.paused) {
      try {
        activeVideoEl.playbackRate = spd;
      } catch (_) {}
    }
  }

  document.querySelectorAll(".spd-btn").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const spd = Number(btn.dataset.speed) || 1;
      setSpeed(spd);
    });
  });

  /* ---------------- 墨韵文字动画 ---------------- */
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

  /* ---------------- Canvas 逐笔水墨渲染器 ---------------- */
  function ensureCanvas(canvasEl) {
    if (!canvasEl) return null;
    if (canvasEl.width !== CANVAS_W || canvasEl.height !== CANVAS_H) {
      canvasEl.width = CANVAS_W;
      canvasEl.height = CANVAS_H;
    }
    return canvasEl.getContext("2d");
  }

  function clearCanvas(canvasEl) {
    if (!canvasEl) return;
    const ctx = ensureCanvas(canvasEl);
    if (ctx) ctx.clearRect(0, 0, canvasEl.width, canvasEl.height);
    canvasEl.classList.remove("fading");
  }

  function drawStrokeSlice(ctx, st, maxDistInStroke, sx, sy, rgb, alpha, showTip) {
    const pts = st.pts;
    const ws = st.w;
    const cum = st._cum;
    if (!pts || pts.length === 0) return;

    const r = rgb[0], g = rgb[1], b = rgb[2];
    const strokeStyle = `rgba(${r},${g},${b},${alpha.toFixed(3)})`;
    ctx.strokeStyle = strokeStyle;
    ctx.fillStyle = strokeStyle;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    if (pts.length === 1) {
      const rad = Math.max(0.6, ((ws && ws[0]) || 1.2) * sx * 0.5);
      ctx.beginPath();
      ctx.arc(pts[0][0] * sx, pts[0][1] * sy, rad, 0, Math.PI * 2);
      ctx.fill();
      return;
    }

    let tipX = pts[0][0] * sx;
    let tipY = pts[0][1] * sy;
    let tipR = ((ws && ws[0]) || 1.0) * sx * 0.55;

    for (let i = 1; i < pts.length; i++) {
      const d0 = cum[i - 1];
      const d1 = cum[i];
      if (d0 >= maxDistInStroke) break;

      const x0 = pts[i - 1][0] * sx;
      const y0 = pts[i - 1][1] * sy;
      let x1 = pts[i][0] * sx;
      let y1 = pts[i][1] * sy;
      let w0 = (ws && ws[i - 1] !== undefined ? ws[i - 1] : 1.2) * sx;
      let w1 = (ws && ws[i] !== undefined ? ws[i] : w0 / sx) * sx;

      if (d1 > maxDistInStroke && d1 > d0) {
        const frac = (maxDistInStroke - d0) / (d1 - d0);
        x1 = x0 + (x1 - x0) * frac;
        y1 = y0 + (y1 - y0) * frac;
        w1 = w0 + (w1 - w0) * frac;
      }

      ctx.lineWidth = Math.max(0.8, (w0 + w1) * 0.5);
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.lineTo(x1, y1);
      ctx.stroke();

      tipX = x1;
      tipY = y1;
      tipR = Math.max(1.2, w1 * 0.6);
    }

    if (showTip) {
      ctx.save();
      ctx.fillStyle = `rgba(${r},${g},${b},0.35)`;
      ctx.beginPath();
      ctx.arc(tipX, tipY, tipR + 2.4, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  }

  function renderElementProgress(canvasEl, elemKey, progress) {
    if (!canvasEl || !strokesData || !strokesData.elements[elemKey]) return { drawn: 0, total: 0 };
    const ctx = ensureCanvas(canvasEl);
    if (!ctx) return { drawn: 0, total: 0 };

    const el = strokesData.elements[elemKey];
    const sx = CANVAS_W / strokesData.width_mm;
    const sy = CANVAS_H / strokesData.height_mm;
    const paints = strokesData.paints || {};
    const tones = strokesData.tones || {};

    ctx.clearRect(0, 0, CANVAS_W, CANVAS_H);
    const p = Math.max(0, Math.min(1, progress));
    if (p <= 0) return { drawn: 0, total: el.strokes.length };

    const targetDist = p * el._totalDist;
    let drawnCount = 0;

    for (let i = 0; i < el.strokes.length; i++) {
      const st = el.strokes[i];
      if (targetDist <= st._start) break;
      drawnCount = i + 1;
      const inStroke = Math.min(st._len, targetDist - st._start);
      const isTip = p < 0.995 && targetDist < st._end + 0.01;
      const rgb = paints[st.p] || [64, 46, 33];
      const baseAlpha = tones[st.t] !== undefined ? tones[st.t] : 0.9;
      const alpha = Math.min(0.95, Math.max(0.2, baseAlpha * 0.94));
      drawStrokeSlice(ctx, st, inStroke, sx, sy, rgb, alpha, isTip);
    }

    return { drawn: drawnCount, total: el.strokes.length };
  }

  /* ---------------- 逐笔动画 + Isaac Sim 视频同步控制器 ---------------- */
  let activeJob = null;

  function setLayerRevealed(scopeSelector, cat, src, instant) {
    document.querySelectorAll(`${scopeSelector} .bm-layer[data-cat="${cat}"]`).forEach((img) => {
      if (instant) {
        img.classList.add("instant");
      } else {
        img.classList.remove("instant");
      }
      if (img.getAttribute("src") !== src) {
        img.onload = () => {
          requestAnimationFrame(() => {
            img.classList.add("revealed");
            if (instant) {
              requestAnimationFrame(() => img.classList.remove("instant"));
            }
          });
        };
        img.src = src;
      } else {
        requestAnimationFrame(() => {
          img.classList.add("revealed");
          if (instant) {
            requestAnimationFrame(() => img.classList.remove("instant"));
          }
        });
      }
    });
  }

  function preloadImage(src) {
    if (!src) return;
    const im = new Image();
    im.src = src;
  }

  function cancelActiveJob(fastFinishPrevious) {
    if (!activeJob) return;
    const job = activeJob;
    activeJob = null;
    job.cancelled = true;
    if (job.rafId) cancelAnimationFrame(job.rafId);
    if (job.fadeTimer) clearTimeout(job.fadeTimer);
    if (job.videoEl) {
      try {
        job.videoEl.pause();
        job.videoEl.onloadedmetadata = null;
        job.videoEl.onerror = null;
        job.videoEl.onended = null;
      } catch (_) {}
      if (activeVideoEl === job.videoEl) activeVideoEl = null;
    }
    if (job.simCard) job.simCard.classList.remove("is-playing");

    if (fastFinishPrevious && !job.finalized && job.cat && job.src) {
      job.finalized = true;
      clearCanvas(job.canvasEl);
      setLayerRevealed(job.revealScope, job.cat, job.src, true);
    } else if (!fastFinishPrevious) {
      clearCanvas(job.canvasEl);
    }
    if (job.resolve) job.resolve(false);
  }

  function startProgressiveDraw(opts) {
    /*
     * opts: {
     *   cat, key, src, elemName,
     *   canvasEl, revealScope,
     *   robotLineEl, simCard, simVideo, simBadge,
     *   fastFinishPrev: true
     * }
     */
    if (opts.fastFinishPrev !== false) {
      cancelActiveJob(true);
    } else {
      cancelActiveJob(false);
    }

    const catLabel = DATA.CAT_ZH[opts.cat] || opts.cat;
    preloadImage(opts.src);

    // Ensure the target PNG layer starts hidden until strokes complete
    document.querySelectorAll(`${opts.revealScope} .bm-layer[data-cat="${opts.cat}"]`).forEach((img) => {
      img.classList.remove("revealed", "instant");
      img.src = opts.src;
    });

    const job = {
      cat: opts.cat,
      key: opts.key,
      src: opts.src,
      elemName: opts.elemName,
      canvasEl: opts.canvasEl,
      revealScope: opts.revealScope,
      robotLineEl: opts.robotLineEl,
      simCard: opts.simCard,
      videoEl: opts.simVideo,
      simBadge: opts.simBadge,
      cancelled: false,
      finalized: false,
      rafId: 0,
      fadeTimer: 0,
      resolve: null,
    };
    activeJob = job;

    const setStatus = (robotHtml, badgeText) => {
      if (job.cancelled) return;
      if (job.robotLineEl && robotHtml) job.robotLineEl.innerHTML = robotHtml;
      if (job.simBadge && badgeText) job.simBadge.textContent = badgeText;
    };

    const finalizeLayer = () => {
      if (job.cancelled || job.finalized) return;
      job.finalized = true;
      if (job.rafId) cancelAnimationFrame(job.rafId);
      if (job.simCard) job.simCard.classList.remove("is-playing");
      if (job.videoEl && activeVideoEl === job.videoEl) activeVideoEl = null;

      // Render final 100% strokes, then softly crossfade to authentic rice-paper PNG
      renderElementProgress(job.canvasEl, job.key, 1.0);
      setLayerRevealed(job.revealScope, job.cat, job.src, false);

      setStatus(
        `<span class="dot"></span>落墨${catLabel}：${job.elemName}`,
        `落墨${catLabel}：${job.elemName} · 笔成`
      );

      if (job.canvasEl) {
        job.canvasEl.classList.add("fading");
        job.fadeTimer = setTimeout(() => {
          if (activeJob === job || !job.cancelled) {
            clearCanvas(job.canvasEl);
          }
          if (activeJob === job) activeJob = null;
          if (job.resolve) job.resolve(true);
        }, 460);
      } else {
        if (activeJob === job) activeJob = null;
        if (job.resolve) job.resolve(true);
      }
    };

    const runPureCanvasFallback = () => {
      if (job.cancelled) return;
      if (job.simCard) {
        job.simCard.classList.add("is-compact", "is-playing");
      }
      clearCanvas(job.canvasEl);

      const elData = strokesData && strokesData.elements[job.key];
      if (!elData || !elData.strokes || elData.strokes.length === 0) {
        finalizeLayer();
        return;
      }

      // Brisk, natural sped-up pace: ~2.6s - 3.4s at 1x speed
      const baseMs = Math.min(3400, Math.max(2600, 2350 + elData.strokes.length * 12));
      let virtualMs = 0;
      let lastTs = performance.now();

      setStatus(
        `<span class="dot"></span>落墨${catLabel}：${job.elemName} · 逐笔运笔中`,
        `落墨${catLabel}：${job.elemName} · 逐笔运笔中`
      );

      const tick = (now) => {
        if (job.cancelled) return;
        const dt = Math.min(80, Math.max(0, now - lastTs));
        lastTs = now;
        virtualMs += dt * S.speed;
        const progress = Math.min(1, virtualMs / baseMs);
        const info = renderElementProgress(job.canvasEl, job.key, progress);
        if (job.simBadge) {
          job.simBadge.textContent = `落墨${catLabel}：${job.elemName} · ${info.drawn}/${info.total} 笔`;
        }
        if (progress >= 1) {
          finalizeLayer();
          return;
        }
        job.rafId = requestAnimationFrame(tick);
      };
      job.rafId = requestAnimationFrame(tick);
    };

    const runVideoSynced = (clipInfo) => {
      if (job.cancelled) return;
      const vid = job.videoEl;
      if (!vid) {
        runPureCanvasFallback();
        return;
      }

      let fellBack = false;
      const fallbackOnce = () => {
        if (fellBack || job.cancelled) return;
        fellBack = true;
        if (!clipsManifest) clipsProbeFailed = true;
        try {
          vid.pause();
          vid.removeAttribute("src");
          vid.load();
        } catch (_) {}
        if (activeVideoEl === vid) activeVideoEl = null;
        runPureCanvasFallback();
      };

      vid.onloadedmetadata = null;
      vid.onerror = null;
      vid.onended = null;
      vid.muted = true;
      vid.playsInline = true;

      let metaTimeout = setTimeout(() => {
        if (!vid.readyState || vid.readyState < 1) fallbackOnce();
      }, 2200);

      vid.onerror = () => {
        clearTimeout(metaTimeout);
        fallbackOnce();
      };

      vid.onloadedmetadata = () => {
        clearTimeout(metaTimeout);
        if (job.cancelled || fellBack) return;

        const dur =
          Number.isFinite(vid.duration) && vid.duration > 0
            ? vid.duration
            : clipInfo.duration || 6.0;
        const drawStart =
          clipInfo.drawStart !== null ? clipInfo.drawStart : dur * 0.25;
        const drawEnd =
          clipInfo.drawEnd !== null ? clipInfo.drawEnd : dur * 0.92;

        if (job.simCard) {
          job.simCard.classList.remove("is-compact");
          job.simCard.classList.add("is-playing");
        }
        clearCanvas(job.canvasEl);
        activeVideoEl = vid;

        try {
          vid.currentTime = 0;
          vid.playbackRate = S.speed;
        } catch (_) {}

        let lastPhase = "";
        const syncLoop = () => {
          if (job.cancelled || fellBack) return;
          const t = vid.currentTime || 0;
          if (t < drawStart) {
            if (lastPhase !== "dip") {
              lastPhase = "dip";
              clearCanvas(job.canvasEl);
              setStatus(
                `<span class="dot"></span>机械臂调色盘蘸墨润笔中…`,
                `机械臂调色盘蘸墨润笔中…`
              );
            }
          } else if (t <= drawEnd && !vid.ended) {
            const p = Math.max(0, Math.min(1, (t - drawStart) / Math.max(0.05, drawEnd - drawStart)));
            renderElementProgress(job.canvasEl, job.key, p);
            if (lastPhase !== "draw") {
              lastPhase = "draw";
              setStatus(
                `<span class="dot"></span>落墨${catLabel}：${job.elemName} · 逐笔运笔中`,
                `落墨${catLabel}：${job.elemName} · 逐笔运笔中`
              );
            }
          } else {
            finalizeLayer();
            return;
          }
          job.rafId = requestAnimationFrame(syncLoop);
        };

        vid.onended = () => {
          if (!job.cancelled && !fellBack) finalizeLayer();
        };

        const playPromise = vid.play();
        if (playPromise && typeof playPromise.then === "function") {
          playPromise
            .then(() => {
              if (!job.cancelled && !fellBack) {
                try {
                  vid.playbackRate = S.speed;
                } catch (_) {}
                job.rafId = requestAnimationFrame(syncLoop);
              }
            })
            .catch(() => fallbackOnce());
        } else {
          job.rafId = requestAnimationFrame(syncLoop);
        }
      };

      vid.src = clipInfo.url;
      vid.load();
    };

    return new Promise((resolve) => {
      job.resolve = resolve;
      Promise.all([strokesReady, manifestReady]).then(() => {
        if (job.cancelled) return;
        const clipInfo = getClipInfo(job.key);
        if (clipInfo) {
          runVideoSynced(clipInfo);
        } else {
          runPureCanvasFallback();
        }
      });
    });
  }

  /* ---------------- 书签叠层渲染 ---------------- */
  function clearBookmarkLayers() {
    S.replayingArm = false;
    cancelActiveJob(false);
    S.layers = { sky: null, plant: null, creature: null, ground: null };
    S.elems = { sky: null, plant: null, creature: null, ground: null };
    S.drawOrder = [];

    document.querySelectorAll(".bm-layer").forEach((img) => {
      img.classList.remove("revealed", "instant");
      img.removeAttribute("src");
    });
    clearCanvas($("#bm-quiz-canvas"));
    clearCanvas($("#bm-finish-canvas"));

    const stamp = $("#bm-seal-stamp");
    if (stamp) {
      stamp.classList.remove("stamped");
      stamp.removeAttribute("src");
    }

    const qCard = $("#sim-quiz-card");
    if (qCard) {
      qCard.classList.add("is-compact");
      qCard.classList.remove("is-playing");
    }
    const qBadge = $("#sim-quiz-badge");
    if (qBadge) qBadge.textContent = "等待落墨…";

    const fCard = $("#sim-finish-card");
    if (fCard) {
      fCard.classList.add("hidden", "is-compact");
      fCard.classList.remove("is-playing");
    }
    const btnArm = $("#btn-replay-arm");
    if (btnArm) btnArm.textContent = "回放机械臂完整作画";
  }

  function applyLayer(cat, src, elemName) {
    if (!cat || !src) return;
    S.layers[cat] = src;
    S.elems[cat] = elemName;
    const key = layerKeyFromSrc(src);

    // Track draw order for full replay on finish screen
    S.drawOrder = S.drawOrder.filter((item) => item.cat !== cat);
    S.drawOrder.push({ cat, key, src, elemName });

    // Start progressive stroke-by-stroke painting on #bm-quiz (and reveal on both #bm-quiz and #bm-finish when finished)
    startProgressiveDraw({
      cat,
      key,
      src,
      elemName,
      canvasEl: $("#bm-quiz-canvas"),
      revealScope: ".bookmark",
      robotLineEl: $("#robot-quiz"),
      simCard: $("#sim-quiz-card"),
      simVideo: $("#sim-quiz-video"),
      simBadge: $("#sim-quiz-badge"),
      fastFinishPrev: true,
    });
  }

  function applySealStamp(sealObj) {
    if (!sealObj) return;
    S.chosenSeal = sealObj;
    const stamp = $("#bm-seal-stamp");
    if (stamp && !S.replayingArm) {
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
    entry.options.forEach((o) => {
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
    // If the final element is still painting on #bm-quiz, transfer it cleanly onto #bm-finish!
    const lastPending =
      activeJob && !activeJob.finalized
        ? {
            cat: activeJob.cat,
            key: activeJob.key,
            src: activeJob.src,
            elemName: activeJob.elemName,
          }
        : null;

    if (lastPending) {
      cancelActiveJob(false);
    }

    // Ensure all already-finished layers are shown on #bm-finish
    for (const cat of ["sky", "plant", "creature", "ground"]) {
      if (S.layers[cat] && (!lastPending || lastPending.cat !== cat)) {
        setLayerRevealed("#bm-finish", cat, S.layers[cat], true);
      }
    }

    $("#note-wait").classList.remove("hidden");
    $("#note-body").classList.add("hidden");
    show("finish");
    speak("谢谢你。机器人正在为你作画，也在为你写一张小便签。", DATA.FINISH_AUDIO);

    if (lastPending) {
      const fCard = $("#sim-finish-card");
      if (fCard) fCard.classList.remove("hidden");
      startProgressiveDraw({
        cat: lastPending.cat,
        key: lastPending.key,
        src: lastPending.src,
        elemName: lastPending.elemName,
        canvasEl: $("#bm-finish-canvas"),
        revealScope: "#bm-finish",
        robotLineEl: $("#robot-finish"),
        simCard: fCard,
        simVideo: $("#sim-finish-video"),
        simBadge: $("#sim-finish-badge"),
        fastFinishPrev: false,
      }).then((completed) => {
        if (completed && !S.replayingArm) {
          $("#robot-finish").textContent = "水墨已干 · 可回放完整作画或右侧换盖 12 枚实刻印章";
        }
      });
    } else {
      $("#robot-finish").textContent = "水墨已干 · 可回放完整作画或右侧换盖 12 枚实刻印章";
    }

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

  /* ---------------- 回放机械臂完整作画（从空白宣纸逐一重绘 4 重元素） ---------------- */
  let replaySeq = 0;

  function restoreFullFinishBookmark() {
    for (const cat of ["sky", "plant", "creature", "ground"]) {
      if (S.layers[cat]) {
        setLayerRevealed("#bm-finish", cat, S.layers[cat], true);
      }
    }
    clearCanvas($("#bm-finish-canvas"));
    if (S.chosenSeal) {
      const stamp = $("#bm-seal-stamp");
      if (stamp) {
        stamp.src = S.chosenSeal.file;
        stamp.alt = S.chosenSeal.name;
        requestAnimationFrame(() => stamp.classList.add("stamped"));
      }
    }
  }

  async function toggleFullArmReplay() {
    const btn = $("#btn-replay-arm");
    const fCard = $("#sim-finish-card");

    if (S.replayingArm) {
      replaySeq += 1;
      S.replayingArm = false;
      cancelActiveJob(false);
      restoreFullFinishBookmark();
      if (btn) btn.textContent = "回放机械臂完整作画";
      if (fCard) fCard.classList.remove("is-playing");
      $("#robot-finish").textContent = "水墨已干 · 可在右侧换盖 12 枚实刻印章";
      return;
    }

    const items =
      S.drawOrder.length > 0
        ? S.drawOrder.slice()
        : ["sky", "plant", "creature", "ground"]
            .filter((cat) => S.layers[cat])
            .map((cat) => ({
              cat,
              key: layerKeyFromSrc(S.layers[cat]),
              src: S.layers[cat],
              elemName: S.elems[cat] || "",
            }));

    if (items.length === 0) return;

    const mySeq = ++replaySeq;
    S.replayingArm = true;
    cancelActiveJob(false);
    if (btn) btn.textContent = "停止回放";
    if (fCard) fCard.classList.remove("hidden");

    // Reset #bm-finish to blank rice paper
    document.querySelectorAll("#bm-finish .bm-layer").forEach((img) => {
      img.classList.remove("revealed", "instant");
    });
    const stamp = $("#bm-seal-stamp");
    if (stamp) stamp.classList.remove("stamped");
    clearCanvas($("#bm-finish-canvas"));

    for (let i = 0; i < items.length; i++) {
      if (!S.replayingArm || mySeq !== replaySeq) return;
      const item = items[i];
      await startProgressiveDraw({
        cat: item.cat,
        key: item.key,
        src: item.src,
        elemName: item.elemName,
        canvasEl: $("#bm-finish-canvas"),
        revealScope: "#bm-finish",
        robotLineEl: $("#robot-finish"),
        simCard: fCard,
        simVideo: $("#sim-finish-video"),
        simBadge: $("#sim-finish-badge"),
        fastFinishPrev: false,
      });
      if (!S.replayingArm || mySeq !== replaySeq) return;
      if (i < items.length - 1) await sleep(220);
    }

    if (!S.replayingArm || mySeq !== replaySeq) return;
    S.replayingArm = false;
    if (btn) btn.textContent = "回放机械臂完整作画";

    // Re-stamp the chosen red seal at the end of replay
    if (S.chosenSeal && stamp) {
      stamp.src = S.chosenSeal.file;
      stamp.alt = S.chosenSeal.name;
      requestAnimationFrame(() => stamp.classList.add("stamped"));
    }
    $("#robot-finish").textContent = "回放完成 · 四重水墨与闲章已落成";
    const fBadge = $("#sim-finish-badge");
    if (fBadge) fBadge.textContent = "完整作画回放完成";
  }

  $("#btn-replay-arm").addEventListener("click", () => {
    toggleFullArmReplay();
  });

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
    replaySeq += 1;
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
