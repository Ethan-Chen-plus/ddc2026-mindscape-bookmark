"""心境書籤 · 展台後台（只用 Python 標準庫，無需安裝依賴）。

  cd v2/app && python3 server.py            # 預設 0.0.0.0:8080
  平板打開 http://<電腦IP>:8080/

環境變數：
  PORT=8080
  SIM_SPEED=3        機器人模擬的加速倍數（1 = 真實速度）。接上真機後不再使用。

機器人：
  RobotSim 用 scheduler.Scheduler 按「即答即畫 + 合併同色 + 量子順筆」取筆，按估算時間「假裝」畫，同時把筆觸畫進預覽畫布。
  接真機時，只需把 RobotSim._execute(stroke, wash) 換成實際下發軌跡並等待完成（介面不變）。

便籤：
  call_llm(system, user) 支援 OpenDev / Anthropic / OpenAI 兼容介面（讀取 .env.local）；未配置時用 fallback_note() 生成示範便籤。
"""
import hashlib
import io
import json
import math
import os
import random
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))


def _boot_env_local():
    """啟動時自動載入 ROOT/.env.local，注入 os.environ.setdefault(k, v)（跳過註釋與空值）。"""
    env_path = ROOT / ".env.local"
    if not env_path.is_file():
        return
    try:
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
                v = v[1:-1].strip()
            if k and v:
                os.environ.setdefault(k, v)
    except Exception:
        traceback.print_exc()


_boot_env_local()

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import layout as LY  # noqa: E402
import quiz_data as QD  # noqa: E402
from catalog import CATS, PAINT_ORDER, TONE_ORDER, compose, element, render as render_combo  # noqa: E402
from note_prompt import CLOSING, FALLBACK, SEALS, build_prompt, parse_and_check  # noqa: E402
from note_prompt import fallback_note as _fallback_note  # noqa: E402
from painter import PAINT, Canvas  # noqa: E402
from scheduler import DEFAULT_START_XY, SPEED, WASH, Scheduler, _greedy_stroke_batch, simulate, stroke_time  # noqa: E402

try:
    from quantum_optimizer import (  # noqa: E402
        get_metis_quota,
        load_env_local,
        optimize_bookmark_combo,
        optimize_stroke_batch,
    )
    if callable(load_env_local):
        load_env_local()
except ImportError:
    load_env_local = None
    get_metis_quota = None
    optimize_stroke_batch = None
    optimize_bookmark_combo = None


def _get_quantum_funcs():
    """支援並行啟動或延遲就緒的 quantum_optimizer 動態載入。"""
    global load_env_local, get_metis_quota, optimize_stroke_batch, optimize_bookmark_combo
    if optimize_bookmark_combo is None or get_metis_quota is None:
        try:
            from quantum_optimizer import (  # noqa: WPS433
                get_metis_quota as _gmq,
                load_env_local as _lel,
                optimize_bookmark_combo as _obc,
                optimize_stroke_batch as _osb,
            )
            load_env_local = _lel
            get_metis_quota = _gmq
            optimize_stroke_batch = _osb
            optimize_bookmark_combo = _obc
        except ImportError:
            pass
    return get_metis_quota, optimize_bookmark_combo


def _resolve_font() -> Path:
    for p in (
        Path("/usr/share/fonts/truetype/arphic-bkai00mp/bkai00mp.ttf"),
        Path("C:/Windows/Fonts/STKAITI.TTF"),
        Path("C:/Windows/Fonts/simkai.ttf"),
    ):
        if p.exists():
            return p
    return Path("/usr/share/fonts/truetype/arphic-bkai00mp/bkai00mp.ttf")


PORT = int(os.environ.get("PORT", "8080"))
SIM_SPEED = float(os.environ.get("SIM_SPEED", "3"))
STATIC = HERE / "static"
STATE_FILE = HERE / "state.json"
NOTES_DIR = HERE / "notes"
FONT = _resolve_font()
MI_PRINTER_DIR = ROOT / "mi_printer"
if MI_PRINTER_DIR.exists():
    sys.path.insert(0, str(MI_PRINTER_DIR))
MI_PRINTER_ENABLED_DEFAULT = os.environ.get("MI_PRINTER_ENABLED", "0").strip().lower() in ("1", "true", "yes", "on")
MI_PRINTER_URL = os.environ.get("MI_PRINTER_URL", "").strip()   # e.g. http://<WindowsIP>:8765/print
MI_PRINTER_KEEPALIVE = float(os.environ.get("MI_PRINTER_KEEPALIVE", "0"))  # e.g. 240s at venue
CAT_ZH = {"sky": "天色", "plant": "植物", "creature": "小生靈", "ground": "地景"}
PAINT_ZH = {k: v[0].split(" ")[1] for k, v in PAINT.items()}


# ================================================================ 朗讀音頻（可選）
def audio_url(text):
    """若 static/audio/<md5前12位>.mp3 存在就用預錄音頻；否則前端用瀏覽器朗讀。"""
    key = hashlib.md5(text.encode("utf-8")).hexdigest()[:12]
    return f"/audio/{key}.mp3" if (STATIC / "audio" / f"{key}.mp3").exists() else None


# ================================================================ 便籤（零依賴大模型呼叫）
def _clean_api_key(val: str) -> str:
    v = (val or "").strip()
    if not v or v.lower().startswith("your_") or "your_" in v.lower():
        return ""
    return v


def _get_llm_api_keys() -> list[str]:
    primary = _clean_api_key(os.environ.get("LLM_API_KEY") or "")
    fallback = _clean_api_key(os.environ.get("LLM_FALLBACK_API_KEY") or "")
    if primary or fallback:
        keys = [k for k in (primary, fallback) if k]
        return list(dict.fromkeys(keys))
    candidates = [
        os.environ.get("ANTHROPIC_API_KEY"),
        os.environ.get("OPENAI_API_KEY"),
    ]
    keys: list[str] = []
    for raw in candidates:
        k = _clean_api_key(raw or "")
        if k and k not in keys:
            keys.append(k)
    return keys


def _get_llm_api_key() -> str:
    keys = _get_llm_api_keys()
    return keys[0] if keys else ""


def _post_json(url: str, headers: dict, payload: dict, timeout: float = 35.0) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _call_anthropic_api(base_url: str, api_key: str, model: str, system: str, user: str) -> str:
    url = f"{base_url}/messages" if base_url.endswith("/v1") else f"{base_url}/v1/messages"
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
        "User-Agent": "curl/8.0",
    }
    body = {
        "model": model,
        "max_tokens": 600,
        "temperature": 0.7,
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }
    resp = _post_json(url, headers, body)
    content = resp.get("content") or []
    for block in content:
        if isinstance(block, dict) and isinstance(block.get("text"), str):
            return block["text"]
    return resp["content"][0]["text"]


def _call_openai_api(base_url: str, api_key: str, model: str, system: str, user: str) -> str:
    url = f"{base_url}/chat/completions" if base_url.endswith("/v1") else f"{base_url}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "curl/8.0",
    }
    body = {
        "model": model,
        "max_tokens": 600,
        "temperature": 0.7,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    resp = _post_json(url, headers, body)
    return resp["choices"][0]["message"]["content"]


def call_llm(system, user):
    """零依賴接入 OpenDev / Anthropic / OpenAI 兼容大模型（支援主備雙 Key 自動切換）；未配置有效 API Key 時拋出 NotImplementedError。"""
    keys = _get_llm_api_keys()
    if not keys:
        raise NotImplementedError("LLM_API_KEY is not configured")

    base_url = (
        os.environ.get("LLM_BASE_URL")
        or os.environ.get("ANTHROPIC_BASE_URL")
        or os.environ.get("OPENAI_BASE_URL")
        or "https://api.anthropic.com"
    ).strip().rstrip("/")
    model = (os.environ.get("LLM_MODEL") or "claude-sonnet-4-20250514").strip()
    style = (os.environ.get("LLM_API_STYLE") or "auto").strip().lower()

    prefer_anthropic = style == "anthropic" or (
        style == "auto" and "anthropic" in base_url.lower() and not base_url.endswith("/v1")
    )
    primary = _call_anthropic_api if prefer_anthropic else _call_openai_api
    secondary = _call_openai_api if prefer_anthropic else _call_anthropic_api

    last_err = None
    for idx, api_key in enumerate(keys):
        try:
            try:
                return primary(base_url, api_key, model, system, user)
            except urllib.error.HTTPError as e:
                if style == "auto" and e.code in (400, 404, 405):
                    return secondary(base_url, api_key, model, system, user)
                raise
            except (KeyError, IndexError, TypeError):
                if style == "auto":
                    return secondary(base_url, api_key, model, system, user)
                raise
        except Exception as e:
            last_err = e
            if idx + 1 < len(keys):
                print(f"[call_llm] primary key #{idx + 1} failed ({type(e).__name__}), switching to fallback key...")
                continue
            raise last_err


KEY_SEAL = ["藏巧於拙", "厚德載物", "喜樂", "隨緣"]          # 示範用：按『最能看出心境』那題的選項推薦


def fallback_note(theme, qset, answers):
    """沒接入大模型時的便籤：按★題的心理反應寫鏡像式評語（見 note_prompt.fallback_note；印章與 KEY_SEAL 一致）。"""
    return _fallback_note(theme, qset, answers)


def generate_note(theme, qset, answers):
    system, user = build_prompt(theme, qset, answers)
    for _ in range(3):
        try:
            note, errs = parse_and_check(call_llm(system, user))
            if not errs:
                return note, "llm"
        except NotImplementedError:
            break
        except Exception:
            traceback.print_exc()
    return fallback_note(theme, qset, answers), "fallback"


# ================================================================ 機器人（模擬）
class RobotSim(threading.Thread):
    """狀態：idle / painting / washing / paused / done（等工作人員擦筆）/ stopped"""

    def __init__(self):
        super().__init__(daemon=True)
        self.lock = threading.RLock()
        self.reset_canvas()
        self.paused = False
        self.stop_flag = False
        self.state = "idle"
        self.expect_more = False           # 觀眾還有畫面題沒答
        self.start()

    def reset_canvas(self, seed=1):
        with getattr(self, "lock", threading.RLock()):
            self.sched = Scheduler(use_quantum=True, quantum_mode="local")
            self.canvas = LY.canvas(seed, clamp=False)       # 書籤內芯 54.5 x 173（含掛繩孔預覽）
            self.total = 0
            self.done_n = 0
            self.current = None             # (類別, 顏料)
            self.names = {}
            self._jpg = None
            self._jpg_ver = -1
            self.ver = 0

    def add(self, cat, name, seed):
        with self.lock:
            n0 = len(self.sched.pool)
            self.sched.add(cat, name, seed)
            for s in self.sched.pool[n0:]:
                s.tag = cat
            self.names[cat] = name
            self.total += len(self.sched.pool) - n0
            if self.state in ("idle", "done"):
                self.state = "painting"

    def snapshot(self):
        with self.lock:
            cat, paint = self.current or (None, None)
            return {"state": self.state, "done": self.done_n, "total": self.total,
                    "element": self.names.get(cat), "category": CAT_ZH.get(cat), "paint": PAINT_ZH.get(paint),
                    "paused": self.paused}

    def jpeg(self, scale=0.36):
        with self.lock:
            if self._jpg_ver != self.ver or self._jpg is None:
                img = np.clip(self.canvas.img * 255, 0, 255).astype(np.uint8)[..., ::-1]
                img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
                self._jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 86])[1].tobytes()
                self._jpg_ver = self.ver
            return self._jpg

    def _sleep(self, sec):
        end = time.time() + sec / SIM_SPEED
        while time.time() < end:
            if self.stop_flag:
                return False
            time.sleep(0.05)
        return True

    def _execute(self, st, wash):
        """真機：在這裡下發軌跡（洗筆 → 蘸色 → 走筆），等待完成。模擬：按估算時間等待。"""
        if wash:
            with self.lock:
                self.state = "washing"
            if not self._sleep(WASH):
                return False
            with self.lock:
                self.state = "painting"
        return self._sleep(stroke_time(st))

    def run(self):
        while True:
            if self.paused or self.state in ("stopped",):
                time.sleep(0.1)
                continue
            with self.lock:
                st, wash = self.sched.next_stroke()
                if st is not None:
                    self.current = (st.tag, st.paint)
            if st is None:
                with self.lock:
                    if self.state in ("painting", "washing") and not self.expect_more:
                        self.state = "done"
                        self.current = None
                time.sleep(0.1)
                continue
            ok = self._execute(st, wash)
            with self.lock:
                if self.stop_flag:
                    self.stop_flag = False
                    continue
                if ok:
                    self.canvas.paint(st)
                    self.done_n += 1
                    self.ver += 1

    # ---- 工作人員操作
    def pause(self, on):
        with self.lock:
            self.paused = on

    def emergency_stop(self):
        with self.lock:
            self.sched.pool.clear()
            self.stop_flag = True
            self.state = "stopped"
            self.expect_more = False

    def ready_for_next(self):
        with self.lock:
            self.reset_canvas(seed=random.randint(1, 999))
            self.state = "idle"
            self.paused = False
            self.stop_flag = False
            self.expect_more = False


# ================================================================ 展台狀態
class Studio:
    def __init__(self):
        self.lock = threading.RLock()
        self.robot = RobotSim()
        self.counters = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
        self.session = None
        self.settings = {"music": True, "music_vol": 0.5, "voice": True, "printer": MI_PRINTER_ENABLED_DEFAULT}   # 平板和工作人員頁共用
        self.printer_lock = threading.Lock()
        self.printer_status = {"state": "ready" if MI_PRINTER_ENABLED_DEFAULT else "preview_only",
                               "mode": "bridge" if MI_PRINTER_URL else "local",
                               "last_image": None, "last_error": None, "last_job_id": None}
        if MI_PRINTER_KEEPALIVE > 0 and not MI_PRINTER_URL:
            threading.Thread(target=self._printer_keepalive_loop, daemon=True).start()

    def save(self):
        STATE_FILE.write_text(json.dumps(self.counters, ensure_ascii=False), encoding="utf-8")

    def public_set(self, qset):
        qs = []
        for q in qset["questions"]:
            qs.append({"q": q["q"], "draw": bool(q["draw"]), "audio": audio_url(q["q"]),
                       "options": [o[0] for o in q["options"]]})
        return {"title": qset["title"], "intro": qset["intro"], "intro_audio": audio_url(qset["intro"]), "questions": qs}

    def start(self):
        with self.lock:
            if self.robot.state not in ("idle",):
                return {"ok": False, "reason": "busy", "robot": self.robot.snapshot()}
            self.session = {"id": uuid.uuid4().hex[:8], "t0": time.time(), "theme": None, "set": None,
                            "answers": [], "seed": random.randint(1, 9999), "note": None}
            e = QD.ENTRY
            return {"ok": True, "session": self.session["id"],
                    "entry": {"q": e["q"], "audio": audio_url(e["q"]),
                              "options": [{"word": w, "sub": sub} for w, sub, _ in e["options"]]}}

    def choose_theme(self, idx):
        with self.lock:
            s = self.session
            theme = QD.ENTRY["options"][idx][2]
            qset = QD.pick_set(theme, self.counters)
            self.save()
            s.update(theme=theme, set=qset, answers=[])
            self.robot.expect_more = True
            return {"ok": True, "theme": theme, "set": self.public_set(qset)}

    def answer(self, qi, opt):
        with self.lock:
            s = self.session
            qs = s["set"]["questions"]
            if qi != len(s["answers"]):
                return {"ok": False, "reason": "order"}
            s["answers"].append(opt)
            q = qs[qi]
            if q["draw"]:
                self.robot.add(q["draw"], q["options"][opt][1], s["seed"])
            if len(s["answers"]) == len(qs):
                self.robot.expect_more = False
                threading.Thread(target=self._make_note, daemon=True).start()
            return {"ok": True}

    def _make_note(self):
        s = self.session
        note, src = generate_note(s["theme"], s["set"], s["answers"])
        with self.lock:
            if self.session is s:
                s["note"] = {"theme": s["theme"], "source": src, "closing": CLOSING, **note}
        NOTES_DIR.mkdir(exist_ok=True)
        (NOTES_DIR / f"{s['id']}.json").write_text(json.dumps(
            {"theme": s["theme"], "set": s["set"]["title"], "answers": s["answers"], "note": note, "source": src},
            ensure_ascii=False, indent=1), encoding="utf-8")
        print_note(s["theme"], note, session_id=s["id"])

    def status(self):
        with self.lock:
            s = self.session
            with self.robot.lock:
                q_stats = dict(self.robot.sched.quantum_stats)
            return {"robot": self.robot.snapshot(), "settings": self.settings, "printer": self.printer_status,
                    "quantum": q_stats,
                    "session": None if not s else {"id": s["id"], "theme": s["theme"], "answered": len(s["answers"]),
                                                   "note": s["note"]}}

    def staff(self, action):
        r = self.robot
        if action == "pause":
            r.pause(True)
        elif action == "resume":
            r.pause(False)
        elif action == "stop":
            r.emergency_stop()
        elif action == "wiped":                       # 已擦筆、已取下書籤 → 可以迎接下一位
            r.ready_for_next()
            with self.lock:
                self.session = None
        elif action == "renote":
            with self.lock:
                if self.session and len(self.session["answers"]) == len(self.session["set"]["questions"]):
                    self.session["note"] = None
                    threading.Thread(target=self._make_note, daemon=True).start()
        elif action == "reprint":
            with self.lock:
                s = self.session
                note = s["note"] if s else None
                theme = s["theme"] if s else None
                sid = s["id"] if s else None
            if note and theme:
                threading.Thread(target=print_note, args=(theme, note), kwargs={"session_id": sid, "force": True}, daemon=True).start()
        elif action == "reset":                       # 觀眾中途離開：清空並回到首頁
            r.emergency_stop()
            r.ready_for_next()
            with self.lock:
                self.session = None
        return {"ok": True, **self.status()}

    def _printer_keepalive_loop(self):
        while True:
            time.sleep(MI_PRINTER_KEEPALIVE)
            if not self.settings.get("printer"):
                continue
            if not self.printer_lock.acquire(blocking=False):
                continue
            try:
                from xiaomi_printer import MiPocketPrinter, load_config
                cfg = load_config()
                with MiPocketPrinter(cfg["address"], cfg["token"]) as p:
                    p.retime()
                    st = p.status()
                    self.printer_status["battery_pct"] = st.get("battery_pct")
            except Exception as e:
                print(f"[mi_printer keepalive] {e}")
            finally:
                self.printer_lock.release()

    def test_paint(self, picks, seed):
        """調試頁：讓機器人模擬直接畫一個組合（植物先，其餘合併按色）。只在沒有觀眾時可用。"""
        with self.lock:
            if self.session is not None:
                return {"ok": False, "reason": "有觀眾正在答題"}
            self.robot.emergency_stop()
            self.robot.ready_for_next()
            self.robot.expect_more = False
            for cat in ("plant", "sky", "creature", "ground"):
                if picks.get(cat):
                    self.robot.add(cat, picks[cat], seed)
            return {"ok": True}


# ================================================================ 量子軌跡疊加圖與緩存
RENDER_CACHE = {}
QUANTUM_PREVIEW_KEYS = ("primary_qubo_vars", "air_before_mm", "air_after_mm", "saved_mm", "saved_pct", "saved_sec")


def _fallback_optimize_combo(picks, seed=1, mode="local"):
    """當 quantum_optimizer 尚未就緒時的零依賴組合級兜底（保持相同輸出欄位契約）。"""
    t0 = time.perf_counter()
    seq = compose(picks.get("sky"), picks.get("plant"), picks.get("creature"), picks.get("ground"), seed)
    before_segs, after_segs = [], []
    air_before, air_after = 0.0, 0.0
    max_n = 0
    primary_paint = None
    batches = []

    paints = []
    for st in seq:
        if not paints or paints[-1] != st.paint:
            paints.append(st.paint)

    cur_b = DEFAULT_START_XY
    cur_a = DEFAULT_START_XY
    idx = 0
    while idx < len(seq):
        p = seq[idx].paint
        j = idx
        while j < len(seq) and seq[j].paint == p:
            j += 1
        grp = seq[idx:j]
        idx = j

        # 原序空移段
        for s in grp:
            p0 = tuple(s.pts[0])
            if math.dist(cur_b, p0) > 0.2:
                before_segs.append((cur_b, p0, p))
            air_before += math.dist(cur_b, p0)
            cur_b = tuple(s.pts[-1])

        # 優化後空移段
        ordered, binfo = _greedy_stroke_batch(grp, start_xy=cur_a) if len(grp) >= 3 else (grp, {})
        for s in ordered:
            p0 = tuple(s.pts[0])
            if math.dist(cur_a, p0) > 0.2:
                after_segs.append((cur_a, p0, p))
            air_after += math.dist(cur_a, p0)
            cur_a = tuple(s.pts[-1])

        if len(grp) > max_n:
            max_n = len(grp)
            primary_paint = p
        batches.append({"paint": p, "count": len(grp), **binfo})

    saved_mm = max(0.0, air_before - air_after)
    saved_pct = (saved_mm / air_before * 100.0) if air_before > 1e-6 else 0.0
    air_speed = 35.0
    saved_sec = saved_mm / air_speed
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    return {
        "ok": True,
        "mode": mode,
        "solver_used": "greedy_fallback",
        "task_id": None,
        "primary_paint": primary_paint or "",
        "primary_qubo_vars": max_n * max_n,
        "energy": 0.0,
        "strokes_count": len(seq),
        "air_before_mm": round(air_before, 1),
        "air_after_mm": round(air_after, 1),
        "saved_mm": round(saved_mm, 1),
        "saved_pct": round(saved_pct, 1),
        "saved_sec": round(saved_sec, 1),
        "elapsed_ms": elapsed_ms,
        "batches": batches,
        "before_segments": before_segs,
        "after_segments": after_segs,
    }


def _draw_dashed_line(img, p1, p2, color_bgr, thickness, dash_px, gap_px):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    if dist < 1.0:
        return
    ux, uy = dx / dist, dy / dist
    step = max(2, dash_px + gap_px)
    pos = 0.0
    while pos < dist:
        end = min(dist, pos + dash_px)
        a = (int(round(p1[0] + ux * pos)), int(round(p1[1] + uy * pos)))
        b = (int(round(p1[0] + ux * end)), int(round(p1[1] + uy * end)))
        cv2.line(img, a, b, color_bgr, thickness, cv2.LINE_AA)
        pos += step


def _render_overlay_jpeg(cv: Canvas, qinfo: dict, scale: float = 0.42) -> bytes:
    """在淺色半透明化的水彩書籤底圖上繪製空移對比（珊瑚紅細虛線=原序折返，青黛金青流線=量子順筆）。"""
    px_x = cv.W / cv.w_mm
    px_y = cv.H / cv.h_mm

    def to_px(pt):
        return (int(round(float(pt[0]) * px_x)), int(round(float(pt[1]) * px_y)))

    # 宣紙柔化水彩底圖（保留約 34% 原畫墨韻，襯托雙軌跡）
    paper_rgb = np.array([0.965, 0.945, 0.902], dtype=np.float32)
    faded_rgb = 0.34 * cv.img + 0.66 * paper_rgb
    base_bgr = np.clip(faded_rgb * 255.0, 0, 255).astype(np.uint8)[..., ::-1].copy()

    # 1) 優化前空移：半透明珊瑚紅細虛線
    before_segs = qinfo.get("before_segments") or []
    if before_segs:
        layer_before = base_bgr.copy()
        th_b = max(2, int(round(0.30 * px_x)))
        dash_px = max(8, int(round(2.1 * px_x)))
        gap_px = max(6, int(round(1.4 * px_x)))
        coral_bgr = (66, 80, 214)  # RGB(214, 80, 66) 珊瑚朱紅
        for seg in before_segs:
            if len(seg) >= 2:
                _draw_dashed_line(layer_before, to_px(seg[0]), to_px(seg[1]), coral_bgr, th_b, dash_px, gap_px)
        base_bgr = cv2.addWeighted(layer_before, 0.50, base_bgr, 0.50, 0.0)

    # 2) 優化後空移：清晰青黛 / 金青連貫流線 + 微光襯邊與節點
    after_segs = qinfo.get("after_segments") or []
    if after_segs:
        layer_glow = base_bgr.copy()
        th_glow = max(4, int(round(0.78 * px_x)))
        gold_cyan_bgr = (162, 180, 74)  # 金青柔光外襯
        for seg in after_segs:
            if len(seg) >= 2:
                cv2.line(layer_glow, to_px(seg[0]), to_px(seg[1]), gold_cyan_bgr, th_glow, cv2.LINE_AA)
        base_bgr = cv2.addWeighted(layer_glow, 0.28, base_bgr, 0.72, 0.0)

        layer_after = base_bgr.copy()
        th_a = max(3, int(round(0.46 * px_x)))
        dot_r = max(3, int(round(0.42 * px_x)))
        teal_bgr = (142, 128, 16)       # RGB(16, 128, 142) 青黛色
        deep_teal_bgr = (108, 92, 10)
        for seg in after_segs:
            if len(seg) >= 2:
                p1, p2 = to_px(seg[0]), to_px(seg[1])
                cv2.line(layer_after, p1, p2, teal_bgr, th_a, cv2.LINE_AA)
                cv2.circle(layer_after, p2, dot_r, deep_teal_bgr, -1, cv2.LINE_AA)
        base_bgr = cv2.addWeighted(layer_after, 0.88, base_bgr, 0.12, 0.0)

    out = cv2.resize(base_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()


def _cache_key(picks, seed):
    return hashlib.md5(json.dumps([picks, seed], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def render_preview(picks, seed):
    """調試頁：渲染一個組合，估算『即答即畫』筆數/洗筆/時長，並生成量子順筆空移對比圖。"""
    key = _cache_key(picks, seed)
    _, obc = _get_quantum_funcs()
    cached = RENDER_CACHE.get(key)
    if cached is not None and not (cached.get("is_fallback") and obc is not None):
        return cached["info"]

    cv = render_combo(picks.get("sky"), picks.get("plant"), picks.get("creature"), picks.get("ground"), seed,
                      seal=None, box=True)                    # 調試頁：畫出夾子區和 1 cm 留白框
    img = np.clip(cv.img * 255, 0, 255).astype(np.uint8)[..., ::-1]
    img_small = cv2.resize(img, None, fx=0.42, fy=0.42, interpolation=cv2.INTER_AREA)
    order = [("plant", picks.get("plant")), (None, None), ("sky", picks.get("sky")), (None, None),
             ("creature", picks.get("creature")), ("ground", picks.get("ground"))]
    t, washes, _ = simulate([(c, n) if n else (None, None) for c, n in order])

    is_fallback = False
    if obc is not None:
        try:
            qinfo = obc(picks, seed=seed, mode="local")
        except Exception:
            traceback.print_exc()
            qinfo = _fallback_optimize_combo(picks, seed=seed, mode="local")
            is_fallback = True
    else:
        qinfo = _fallback_optimize_combo(picks, seed=seed, mode="local")
        is_fallback = True

    jpg_q = _render_overlay_jpeg(cv, qinfo, scale=0.42)
    q_summary = {k: qinfo.get(k, 0) for k in QUANTUM_PREVIEW_KEYS}

    RENDER_CACHE[key] = {
        "jpg": cv2.imencode(".jpg", img_small, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes(),
        "jpg_q": jpg_q,
        "cv": cv,
        "is_fallback": is_fallback,
        "info": {
            "url": f"/api/render/{key}.jpg",
            "overlay_url": f"/api/render/{key}_q.jpg",
            "strokes": len(cv.strokes),
            "washes": washes,
            "minutes": round(t / 60, 1),
            "quantum": q_summary,
        },
    }
    if len(RENDER_CACHE) > 300:
        RENDER_CACHE.pop(next(iter(RENDER_CACHE)))
    return RENDER_CACHE[key]["info"]


def quiz_payload():
    sets = {th: [{"title": q["title"], "intro": q["intro"],
                  "questions": [{"q": x["q"], "draw": x["draw"], "key": bool(x.get("key")),
                                 "options": [list(o) for o in x["options"]]} for x in q["questions"]]}
                 for q in v] for th, v in QD.SETS.items()}
    return {"entry": QD.ENTRY, "sets": sets, "elements": {c: list(reg) for c, reg in CATS.items()},
            "cat_zh": CAT_ZH}


def print_note(theme, note, session_id=None, force=False):
    """小米口袋照片打印機接入點：渲染 1040x1560 簡體便籤卡（含實物紅章、不含領取提示），按開關打印。"""
    from note_prompt import render_note
    print("\n" + "=" * 20 + " 便籤 " + "=" * 20 + "\n" + render_note(note, theme) + "\n" + "=" * 46)

    NOTES_DIR.mkdir(exist_ok=True)
    tag = session_id or time.strftime("%Y%m%d_%H%M%S")
    card_path = NOTES_DIR / f"{tag}.png"
    try:
        from note_card import CLOSING_DEFAULT, render_note_card
        render_note_card(theme=theme, note=note, closing=CLOSING_DEFAULT, simplified=True, out_path=card_path)
        STUDIO.printer_status["last_image"] = str(card_path)
        STUDIO.printer_status["last_error"] = None
    except Exception as e:
        traceback.print_exc()
        STUDIO.printer_status.update({"state": "error", "last_error": f"render failed: {e}"})
        return

    enabled = force or STUDIO.settings.get("printer", False)
    if not enabled:
        STUDIO.printer_status["state"] = "preview_only"
        print(f"[mi_printer] 預覽卡已保存：{card_path}（實體打印未開啟；啟動加 MI_PRINTER_ENABLED=1 或在 /staff 開啟）")
        return

    def _do_print():
        with STUDIO.printer_lock:
            STUDIO.printer_status.update({"state": "printing", "last_error": None})
            try:
                if MI_PRINTER_URL:
                    payload = json.dumps({"theme": theme, "note": note, "dry_run": False}, ensure_ascii=False).encode("utf-8")
                    req = urllib.request.Request(MI_PRINTER_URL, data=payload, headers={"Content-Type": "application/json"}, method="POST")
                    with urllib.request.urlopen(req, timeout=180) as resp:
                        res = json.loads(resp.read().decode("utf-8"))
                    if not res.get("ok"):
                        raise RuntimeError(res.get("error") or str(res))
                    STUDIO.printer_status.update({"state": "done", "last_job_id": res.get("job_id")})
                    print(f"[mi_printer bridge] 打印完成：{res}")
                else:
                    from xiaomi_printer import MiPocketPrinter, load_config
                    cfg = load_config()
                    with MiPocketPrinter(cfg["address"], cfg["token"]) as p:
                        jid = p.print_image(card_path, fit="contain", confirm=True, wait=True)
                        STUDIO.printer_status.update({"state": "done", "last_job_id": jid})
                        print(f"[mi_printer local] 打印完成：job_id={jid}, info={p.last_job_info}")
            except Exception as e:
                traceback.print_exc()
                STUDIO.printer_status.update({"state": "error", "last_error": str(e)})

    threading.Thread(target=_do_print, daemon=True).start()


STUDIO = Studio()


# ================================================================ HTTP
MIME = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
        ".jpg": "image/jpeg", ".png": "image/png", ".svg": "image/svg+xml", ".mp3": "audio/mpeg", ".ttf": "font/ttf"}


def _json_default(obj):
    if hasattr(obj, "item"):
        return obj.item()
    return str(obj)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        first = str(args[0]) if args else ""
        if "/api/status" not in first and "/api/preview" not in first and "/api/render/" not in first:
            sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    def _send(self, code, body, ctype="application/json; charset=utf-8", cache=False):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False, default=_json_default).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=86400" if cache else "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            path = "/index.html"
        if path == "/api/status":
            return self._send(200, STUDIO.status())
        if path == "/api/quantum/quota":
            gmq, _ = _get_quantum_funcs()
            if gmq is None:
                return self._send(200, {"ok": False, "error": "quantum_optimizer 尚未就緒"})
            try:
                return self._send(200, gmq())
            except Exception as e:
                traceback.print_exc()
                return self._send(200, {"ok": False, "error": str(e)})
        if path == "/api/preview.jpg":
            return self._send(200, STUDIO.robot.jpeg(), "image/jpeg")
        if path == "/api/note_card.png":
            lp = STUDIO.printer_status.get("last_image")
            if lp and Path(lp).is_file():
                return self._send(200, Path(lp).read_bytes(), "image/png")
            return self._send(404, {"error": "no card yet"})
        if path == "/api/quizdata":
            return self._send(200, quiz_payload())
        if path.startswith("/api/render/") and path.endswith(".jpg"):
            rk = path.split("/")[-1][:-4]
            if rk.endswith("_q") and rk[:-2] in RENDER_CACHE:
                return self._send(200, RENDER_CACHE[rk[:-2]]["jpg_q"], "image/jpeg", cache=False)
            if rk in RENDER_CACHE:
                return self._send(200, RENDER_CACHE[rk]["jpg"], "image/jpeg", cache=True)
        if path in ("/staff", "/studio"):
            path = path + ".html"
        if path == "/font/kai.ttf" and FONT.exists():
            return self._send(200, FONT.read_bytes(), MIME[".ttf"], cache=True)
        f = (STATIC / path.lstrip("/")).resolve()
        if STATIC in f.parents and f.is_file():
            return self._send(200, f.read_bytes(), MIME.get(f.suffix, "application/octet-stream"),
                              cache=f.suffix in (".jpg", ".mp3", ".ttf"))
        self._send(404, {"error": "not found"})

    def do_HEAD(self):
        """只用於前端檢查 static/music/bgm.mp3 或預錄音頻是否存在。"""
        f = (STATIC / urlparse(self.path).path.lstrip("/")).resolve()
        ok = STATIC in f.parents and f.is_file()
        self.send_response(200 if ok else 404)
        self.send_header("Content-Length", str(f.stat().st_size if ok else 0))
        self.end_headers()

    def do_POST(self):
        path = urlparse(self.path).path
        n = int(self.headers.get("Content-Length") or 0)
        data = json.loads(self.rfile.read(n) or b"{}")
        try:
            if path == "/api/start":
                return self._send(200, STUDIO.start())
            if path == "/api/theme":
                return self._send(200, STUDIO.choose_theme(int(data["index"])))
            if path == "/api/answer":
                return self._send(200, STUDIO.answer(int(data["q"]), int(data["option"])))
            if path == "/api/staff":
                return self._send(200, STUDIO.staff(data.get("action", "")))
            if path == "/api/settings":
                with STUDIO.lock:
                    for k in ("music", "voice", "printer"):
                        if k in data:
                            STUDIO.settings[k] = bool(data[k])
                    if "music_vol" in data:
                        STUDIO.settings["music_vol"] = max(0.0, min(1.0, float(data["music_vol"])))
                return self._send(200, {"ok": True, "settings": STUDIO.settings})
            if path == "/api/render":
                return self._send(200, render_preview(data.get("picks", {}), int(data.get("seed", 1))))
            if path == "/api/quantum/solve":
                picks = data.get("picks", {})
                seed = int(data.get("seed", 1))
                mode = str(data.get("mode", "sa")).strip().lower()
                if mode not in ("local", "sa", "cim_fast", "cim_ultra"):
                    mode = "sa"
                _, obc = _get_quantum_funcs()
                if obc is not None:
                    res = obc(picks, int(seed), mode=mode)
                else:
                    res = _fallback_optimize_combo(picks, seed=int(seed), mode=mode)
                # 若緩存已有該組合底圖，同步用最新求解軌跡刷新疊加圖
                key = _cache_key(picks, seed)
                if isinstance(res, dict) and res.get("ok") and key in RENDER_CACHE and "cv" in RENDER_CACHE[key]:
                    RENDER_CACHE[key]["jpg_q"] = _render_overlay_jpeg(RENDER_CACHE[key]["cv"], res, scale=0.42)
                    for k in QUANTUM_PREVIEW_KEYS:
                        if k in res:
                            RENDER_CACHE[key]["info"]["quantum"][k] = res[k]
                    res = {**res, "overlay_url": f"/api/render/{key}_q.jpg?v={int(time.time() * 1000) % 100000}"}
                return self._send(200, res)
            if path == "/api/robot/test":
                return self._send(200, STUDIO.test_paint(data.get("picks", {}), int(data.get("seed", 1))))
            if path == "/api/prompt":
                theme = data["theme"]
                qset = QD.SETS[theme][int(data["set"])]
                answers = [int(a) for a in data["answers"]]
                system, user = build_prompt(theme, qset, answers)
                has_key = bool(_get_llm_api_key())
                live_llm = bool(data.get("live_llm", True))
                if has_key and live_llm:
                    note, src = generate_note(theme, qset, answers)
                    llm_label = "已接入大模型（實時生成）" if src == "llm" else "大模型呼叫異常（已回退示範便籤）"
                else:
                    note = fallback_note(theme, qset, answers)
                    llm_label = (
                        "已配置 API Key（顯示示範便籤）"
                        if has_key
                        else "未接入（顯示的是示範便籤，可在 .env.local 填入 LLM_API_KEY）"
                    )
                return self._send(200, {"system": system, "user": user, "note": note, "llm": llm_label})
        except Exception as e:
            traceback.print_exc()
            return self._send(500, {"ok": False, "error": str(e)})
        self._send(404, {"error": "not found"})


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"心境書籤 · 展台後台已啟動：http://0.0.0.0:{PORT}/   （機器人模擬加速 ×{SIM_SPEED}）")
    srv.serve_forever()
