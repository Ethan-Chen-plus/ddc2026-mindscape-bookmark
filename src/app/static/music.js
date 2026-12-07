/* 背景音樂：瀏覽器實時合成的舒緩環境樂（無版權問題）。
 *  - 五聲音階（D 宮：D E F# A B）的撥弦，像古箏泛音，疏疏落落；偶爾一串上行的「刮奏」
 *  - 底下一層很輕、緩慢變化的長音
 *  - 合成的空間混響
 *  - 若 static/music/bgm.mp3 存在，改為循環播放這首曲子
 * 介面：BGM.start()（需在用戶點擊後呼叫）、BGM.setEnabled(bool)、BGM.setVolume(0..1)、BGM.duck(bool)
 */
"use strict";
const BGM = (() => {
  let ctx = null, master = null, bus = null, started = false, enabled = true, volume = 0.5, ducked = false;
  let analyser = null, timers = [];
  const D = 146.83;                                   // D3
  const SCALE = [0, 2, 4, 7, 9];                      // 宮 商 角 徵 羽
  const note = (deg, oct) => D * Math.pow(2, oct + SCALE[((deg % 5) + 5) % 5] / 12 + Math.floor(deg / 5));

  function level() { return enabled ? volume * (ducked ? 0.35 : 1) : 0; }
  function apply(t = 1.2) {
    if (master) master.gain.setTargetAtTime(level() * 2.4, ctx.currentTime, t / 3);
  }

  function impulse(sec = 1.4) {
    const len = Math.floor(ctx.sampleRate * sec), buf = ctx.createBuffer(2, len, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = buf.getChannelData(ch);
      for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 2.8);
    }
    return buf;
  }

  function pluck(freq, t, vel = 1) {
    const g = ctx.createGain(), f = ctx.createBiquadFilter();
    f.type = "lowpass"; f.Q.value = 0.6;
    f.frequency.setValueAtTime(3200, t); f.frequency.exponentialRampToValueAtTime(700, t + 1.6);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.2 * vel, t + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 3.6);
    const pan = ctx.createStereoPanner ? ctx.createStereoPanner() : null;
    if (pan) pan.pan.value = Math.random() * 0.8 - 0.4;
    [[1, "triangle", 1], [2, "sine", 0.28], [3, "sine", 0.08]].forEach(([m, type, amp]) => {
      const o = ctx.createOscillator(), og = ctx.createGain();
      o.type = type; o.frequency.setValueAtTime(freq * m, t);
      if (m === 1) {                                   // 吟：起音後輕微揉弦
        o.frequency.setValueAtTime(freq, t + 0.35);
        o.frequency.linearRampToValueAtTime(freq * 1.006, t + 0.8);
        o.frequency.linearRampToValueAtTime(freq, t + 1.3);
      }
      og.gain.value = amp; o.connect(og); og.connect(f);
      o.start(t); o.stop(t + 3.8);
    });
    f.connect(g); (pan ? (g.connect(pan), pan) : g).connect(bus);
  }

  function pad(degs, t, dur) {
    degs.forEach((deg) => {
      const g = ctx.createGain(), f = ctx.createBiquadFilter();
      f.type = "lowpass"; f.frequency.value = 600;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.linearRampToValueAtTime(0.03, t + dur * 0.35);
      g.gain.linearRampToValueAtTime(0.0001, t + dur);
      [-4, 4].forEach((cents) => {
        const o = ctx.createOscillator();
        o.type = "sine"; o.frequency.value = note(deg, -1); o.detune.value = cents;
        o.connect(f); o.start(t); o.stop(t + dur + 0.1);
      });
      f.connect(g); g.connect(bus);
    });
  }

  // 一個個樂句：疏落的單音 → 偶爾一串刮奏 → 留白
  let deg = 7;
  function phrase() {
    if (!started) return;
    const t = ctx.currentTime + 0.05;
    const r = Math.random();
    if (r < 0.14) {                                    // 上行刮奏
      const start = 3 + Math.floor(Math.random() * 3);
      for (let i = 0; i < 5; i++) pluck(note(start + i, 0), t + i * 0.13, 0.55 + i * 0.07);
      deg = start + 4;
    } else {
      deg += [-2, -1, -1, 1, 1, 2, 0][Math.floor(Math.random() * 7)];
      deg = Math.max(2, Math.min(12, deg));
      pluck(note(deg, 0), t, 0.7 + Math.random() * 0.3);
      if (Math.random() < 0.3) pluck(note(deg - 5, 0), t + 0.02, 0.35);      // 低八度輕托
      if (Math.random() < 0.25) pluck(note(deg + (Math.random() < 0.5 ? 1 : -1), 0), t + 0.42, 0.5);
    }
    const gap = r < 0.14 ? 4200 : 1700 + Math.random() * 2600 + (Math.random() < 0.15 ? 3500 : 0);
    timers.push(setTimeout(phrase, gap));
  }

  const CHORDS = [[0, 2, 4], [4, 6, 8], [3, 5, 7], [1, 4, 6]];
  let ci = 0;
  function padLoop() {
    if (!started) return;
    pad(CHORDS[ci % CHORDS.length], ctx.currentTime + 0.05, 14);
    ci += 1;
    timers.push(setTimeout(padLoop, 11000));
  }

  /** 必須在用戶點擊的『同步』調用棧裡執行：建立並解鎖音頻（iOS / Chrome 的自動播放限制）。 */
  function unlock() {
    if (ctx && ctx.state === "running") return;
    try { if (navigator.audioSession) navigator.audioSession.type = "playback"; } catch (e) { /* 舊系統沒有 */ }
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      try { ctx = new AC({ latencyHint: "playback" }); } catch (e) { ctx = new AC(); }
      master = ctx.createGain(); master.gain.value = 0;
      bus = ctx.createGain();
      const dry = ctx.createGain(), wet = ctx.createGain(), rev = ctx.createConvolver();
      rev.buffer = impulse(1.4); dry.gain.value = 0.65; wet.gain.value = 0.45;
      bus.connect(dry); bus.connect(rev); rev.connect(wet);
      const comp = ctx.createDynamicsCompressor();
      comp.threshold.value = -10; comp.ratio.value = 6; comp.attack.value = 0.01; comp.release.value = 0.4;
      dry.connect(master); wet.connect(master); master.connect(comp); comp.connect(ctx.destination);
      analyser = ctx.createAnalyser(); analyser.fftSize = 1024; master.connect(analyser);
    }
    if (ctx.state !== "running") ctx.resume();
  }

  async function start() {
    unlock();                                               // 同步部分：每次點擊都會補一次解鎖
    if (started) return;
    started = true;
    apply(3);
    try {                                                   // 有自備曲子就用它（經同一個已解鎖的音頻輸出）
      const r = await fetch("music/bgm.mp3");
      if (r.ok) {
        const buf = await ctx.decodeAudioData(await r.arrayBuffer());
        const src = ctx.createBufferSource();
        src.buffer = buf; src.loop = true;
        const g = ctx.createGain(); g.gain.value = 1.6;     // 曲子直接進總音量，不加混響
        src.connect(g); g.connect(master); src.start();
        return;
      }
    } catch (e) { /* 沒有曲子，用合成 */ }
    padLoop();
    timers.push(setTimeout(phrase, 800));
  }

  return {
    start,
    get started() { return started; },
    /** 調試用：最近一小段實際輸出的音量（RMS）。 */
    level() {
      if (!analyser) return 0;
      const d = new Float32Array(analyser.fftSize); analyser.getFloatTimeDomainData(d);
      return Math.sqrt(d.reduce((a, x) => a + x * x, 0) / d.length);
    },
    get running() { return !!ctx && ctx.state === "running" && started; },
    setEnabled(on) { enabled = !!on; apply(); },
    setVolume(v) { volume = Math.max(0, Math.min(1, v)); apply(); },
    duck(on) { ducked = !!on; apply(0.8); },
  };
})();
window.BGM = BGM;   // 讓 app.js 裡的 window.BGM 能找到它
