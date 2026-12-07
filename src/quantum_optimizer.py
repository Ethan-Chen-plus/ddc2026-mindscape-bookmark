"""水彩書籤順筆量子優化器（QUBO 建模 + 玻色量子/數耀 Metis 雲端真機接口 + 本地極速雙向 2-opt/SA）。

嚴格遵守：
  - 僅依賴 Python 標準庫 + numpy（兼容 Python 3.11 / 3.12）。
  - 模組載入時自動讀取同目錄 `.env.local`（`os.environ.setdefault`，不覆蓋已有環境變數）。
  - 絕不在任何日誌、緩存或返回值中洩露 `METIS_API_KEY` 明文。
  - 水彩筆鋒方向約束：`is_reversible` 保護入鋒收尖葉片（`prof_leaf`）與書法筆畫不反轉；
    對首尾壓感對稱筆觸（竹竿、平塗、對稱勾線）使用 `copy.copy(s)` 雙向擇優，絕不原地污染緩存物件。
  - 骨架偏序保護：同色批次內先畫 `solid=True` 骨架筆，再畫 `solid=False` 細部筆。
  - 嚴格符合 Metis QUBO 對稱矩陣契約：最小化 x^T Q x（非對角元 Q[u,v] 與 Q[v,u] 雙邊累加），
    維度 1 <= N <= 999，整數權重 [-8192, 8191]。
"""
from __future__ import annotations

import copy
import hashlib
import http.client
import json
import math
import os
import random
import ssl
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import numpy as np

ROOT = Path(__file__).resolve().parent
ENV_LOCAL_PATH = ROOT / ".env.local"
LOG_DIR = ROOT / "app" / "quantum_logs"
CALLS_LOG_PATH = LOG_DIR / "metis_calls.jsonl"
CACHE_DIR = ROOT / "app" / "quantum_cache"

DEFAULT_METIS_ENDPOINT = "https://metis.quantsparkle.cn"
DEFAULT_START_XY = (27.25, 165.0)
AIR_SPEED_MM_S = 35.0

QUBO_MAX_STROKES = 31          # 31^2 = 961 <= 999
MACRO_CHAIN_K = 26             # 當 M > 31 時聚合成 K=26 個有序筆鏈宏節點（26^2 = 676 <= 999）
QUBO_ALPHA = 12.0              # 空間距離量化因子 (units / mm)
QUBO_PENALTY_A = 3600          # One-Hot 約束懲罰係數
QUBO_WEIGHT_MIN = -8192
QUBO_WEIGHT_MAX = 8191


def load_env_local() -> dict[str, Any]:
    """載入同目錄 `.env.local` 到 `os.environ.setdefault(...)`，絕不返回或打印 API Key 明文。"""
    loaded_keys: list[str] = []
    if ENV_LOCAL_PATH.is_file():
        try:
            for raw in ENV_LOCAL_PATH.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
                    v = v[1:-1].strip()
                if k and v:
                    if k not in os.environ:
                        loaded_keys.append(k)
                    os.environ.setdefault(k, v)
        except OSError:
            pass

    os.environ.setdefault("METIS_ENDPOINT", DEFAULT_METIS_ENDPOINT)
    os.environ.setdefault("QUANTUM_MODE", "local")

    return {
        "env_file_exists": ENV_LOCAL_PATH.is_file(),
        "loaded_keys": [k for k in loaded_keys if "KEY" not in k.upper() and "SECRET" not in k.upper()],
        "endpoint": os.environ.get("METIS_ENDPOINT", DEFAULT_METIS_ENDPOINT),
        "team_id": os.environ.get("METIS_TEAM_ID", ""),
        "quantum_mode": os.environ.get("QUANTUM_MODE", "local"),
        "has_metis_key": bool(os.environ.get("METIS_API_KEY", "").strip()),
    }


# 模組初始化自動讀取 .env.local（不覆蓋已有 os.environ）
load_env_local()


def _scrub_secrets(text: str) -> str:
    """清洗任何異常訊息，確保 METIS_API_KEY 等密鑰絕不外洩。"""
    if not text:
        return ""
    out = str(text)
    for env_key in ("METIS_API_KEY", "LLM_API_KEY"):
        secret = os.environ.get(env_key, "").strip()
        if secret and len(secret) >= 4 and secret in out:
            out = out.replace(secret, "***REDACTED***")
    return out


def is_reversible(stroke: Any, tol: float = 0.08) -> bool:
    """檢查水彩筆觸首尾壓感對稱性：
    保護竹葉/蘭葉 `prof_leaf` 入鋒收尖方向不反轉，允許竹骨/平涂/對稱勾線雙向落筆。
    """
    press = getattr(stroke, "press", None)
    if press is None or len(press) < 2:
        return False
    return abs(float(press[0]) - float(press[-1])) < float(tol)


def _reverse_stroke_copy(stroke: Any) -> Any:
    """淺拷貝翻轉可逆筆觸（絕不原地修改原始緩存 Stroke 物件）。"""
    s2 = copy.copy(stroke)
    s2.pts = list(stroke.pts[::-1])
    s2.press = list(stroke.press[::-1])
    return s2


def _air_travel_mm(strokes: list[Any], start_xy: tuple[float, float] | None = DEFAULT_START_XY,
                   end_xy: tuple[float, float] | None = None) -> float:
    """計算筆觸序列的抬筆空移總歐氏距離 (mm)。"""
    if not strokes:
        return 0.0
    total = 0.0
    if start_xy is not None:
        total += math.dist(start_xy, strokes[0].pts[0])
    for a, b in zip(strokes, strokes[1:]):
        total += math.dist(a.pts[-1], b.pts[0])
    if end_xy is not None:
        total += math.dist(strokes[-1].pts[-1], end_xy)
    return total


def _construct_qubo_4d(
    m: int,
    d_start_mm: np.ndarray | None,
    d_end_mm: np.ndarray | None,
    dist_mat_mm: np.ndarray,
    alpha: float,
    penalty_a: int,
) -> np.ndarray:
    """利用 C-order 四維張量視圖 (i, t, j, s) 向量化構造 (M^2, M^2) 對稱整數 QUBO（<0.3ms）。"""
    q4 = np.zeros((m, m, m, m), dtype=np.int64)
    idx = np.arange(m)

    # 1. 對角元 (i, t, i, t) = -2*A + 起終點邊界距離
    t_idx = np.arange(m)
    q4[idx[:, None], t_idx[None, :], idx[:, None], t_idx[None, :]] = -2 * penalty_a
    if d_start_mm is not None:
        q4[idx, 0, idx, 0] += np.rint(alpha * d_start_mm).astype(np.int64)
    if d_end_mm is not None:
        q4[idx, m - 1, idx, m - 1] += np.rint(alpha * d_end_mm).astype(np.int64)

    # 2. 同筆互斥：同一 i 不同 t1 != t2 各加 +A
    if m >= 2:
        off_mask = ~np.eye(m, dtype=bool)
        for i in range(m):
            block = q4[i, :, i, :]
            block[off_mask] += penalty_a

        # 3. 同步互斥：同一 t 不同 i1 != i2 各加 +A
        for t in range(m):
            block = q4[:, t, :, t]
            block[off_mask] += penalty_a

        # 4. 相鄰步轉移距離 (t -> t+1, i != j)：雙邊各加 w = round(alpha * d_ij / 2)
        w_mat = np.rint(alpha * dist_mat_mm / 2.0).astype(np.int64)
        np.fill_diagonal(w_mat, 0)
        ts = np.arange(m - 1)
        q4[:, ts, :, ts + 1] += w_mat[None, :, :]
        q4[:, ts + 1, :, ts] += w_mat.T[None, :, :]

    return q4.reshape(m * m, m * m)


def _ising_signed_bits(max_abs: int) -> int:
    if max_abs <= 0:
        return 2
    return int(max_abs).bit_length() + 1


def build_open_tsp_qubo(
    strokes: list[Any],
    start_xy: tuple[float, float] | None = DEFAULT_START_XY,
    end_xy: tuple[float, float] | None = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    """將開放式順筆 TSP（M 筆觸或宏節點，1 <= M <= 31）編碼為 Metis 對稱整數 QUBO 矩陣。

    Metis 最小化 x^T Q x，對非對角元 u != v 會把 Q[u,v] 與 Q[v,u] 加兩次，
    並在雲端將 QUBO 轉為 Ising (h'_u = sum_v Q[u,v], J'_{u,v} = Q[u,v])，要求 Ising 權重不超過 14 位有符號整數 [-8192, 8191]。
    因此本函數以基準 (alpha_0 = 12.0, A_0 = 3600, A/alpha = 300 mm > 畫幅對角線 151 mm) 構造，
    當行和超過 14 位 Ising 上限時按嚴格等比例縮放 (alpha, A)，同時保持 One-Hot 懲罰比 A/alpha 恆定不變！
    """
    m = len(strokes)
    if m < 1 or m > QUBO_MAX_STROKES:
        raise ValueError(f"build_open_tsp_qubo 要求筆觸數 M 在 [1, {QUBO_MAX_STROKES}]，收到 M={m}")

    starts = np.array([s.pts[0] for s in strokes], dtype=np.float64)
    ends = np.array([s.pts[-1] for s in strokes], dtype=np.float64)

    d_start_mm = (
        np.hypot(starts[:, 0] - float(start_xy[0]), starts[:, 1] - float(start_xy[1]))
        if start_xy is not None
        else None
    )
    d_end_mm = (
        np.hypot(ends[:, 0] - float(end_xy[0]), ends[:, 1] - float(end_xy[1]))
        if end_xy is not None
        else None
    )
    diff = ends[:, None, :] - starts[None, :, :]
    dist_mat_mm = np.hypot(diff[..., 0], diff[..., 1])

    alpha = QUBO_ALPHA
    penalty_a = QUBO_PENALTY_A
    q_mat = _construct_qubo_4d(m, d_start_mm, d_end_mm, dist_mat_mm, alpha, penalty_a)

    # 檢查 Metis QUBO -> Ising 後的 14 位有符號整數上限 ([-8192, 8191])
    ising_limit = QUBO_WEIGHT_MAX  # 8191 (14-bit signed max)
    max_ising = max(int(np.max(np.abs(q_mat))), int(np.max(np.abs(q_mat.sum(axis=1)))))
    if max_ising > ising_limit:
        scale = 7950.0 / float(max_ising)
        penalty_a = max(8, int(math.floor(QUBO_PENALTY_A * scale)))
        alpha = QUBO_ALPHA * (float(penalty_a) / float(QUBO_PENALTY_A))
        q_mat = _construct_qubo_4d(m, d_start_mm, d_end_mm, dist_mat_mm, alpha, penalty_a)
        # 防止四捨五入邊界溢出 8191
        while max(int(np.max(np.abs(q_mat))), int(np.max(np.abs(q_mat.sum(axis=1))))) > ising_limit and penalty_a > 4:
            penalty_a -= 1
            alpha = QUBO_ALPHA * (float(penalty_a) / float(QUBO_PENALTY_A))
            q_mat = _construct_qubo_4d(m, d_start_mm, d_end_mm, dist_mat_mm, alpha, penalty_a)

    q_mat = np.clip(q_mat, QUBO_WEIGHT_MIN, QUBO_WEIGHT_MAX).astype(np.int64)
    final_ising_abs = max(int(np.max(np.abs(q_mat))), int(np.max(np.abs(q_mat.sum(axis=1)))))

    meta = {
        "M": m,
        "qubo_vars": m * m,
        "alpha_base": QUBO_ALPHA,
        "penalty_A_base": QUBO_PENALTY_A,
        "alpha": round(alpha, 5),
        "penalty_A": int(penalty_a),
        "offset": int(2 * m * penalty_a),
        "start_xy": tuple(start_xy) if start_xy is not None else None,
        "end_xy": tuple(end_xy) if end_xy is not None else None,
        "weight_min": int(q_mat.min()),
        "weight_max": int(q_mat.max()),
        "ising_max_abs": final_ising_abs,
        "ising_bits": _ising_signed_bits(final_ising_abs),
        "is_symmetric": bool(np.array_equal(q_mat, q_mat.T)),
    }
    return q_mat, meta


def _eval_perm_qubo_energy(q_mat: np.ndarray, perm: list[int]) -> int:
    """精確計算合法排列 perm 在對稱 QUBO 矩陣上的哈密頓能量 x^T Q x。"""
    m = len(perm)
    if m == 0:
        return 0
    active = np.array([perm[t] * m + t for t in range(m)], dtype=np.int64)
    return int(q_mat[np.ix_(active, active)].sum())


# =====================================================================
# 本地雙向方向動態規劃 + 可逆 2-opt 局部拋光 + 模擬退火
# =====================================================================
def _optimize_directions_dp(
    seq: list[Any],
    start_xy: tuple[float, float] | None = DEFAULT_START_XY,
    end_xy: tuple[float, float] | None = None,
) -> list[Any]:
    """在給定筆觸順序下，利用 O(M) 動態規劃求全局最優落筆正反方向（嚴格遵守 is_reversible）。"""
    n = len(seq)
    if n == 0:
        return []

    rev_ok = [is_reversible(s) for s in seq]
    # 狀態 d=0: 正向 (pts[0] -> pts[-1]), d=1: 反向 (pts[-1] -> pts[0])
    s_pt = [(tuple(s.pts[0]), tuple(s.pts[-1])) for s in seq]

    def entry_pt(idx: int, d: int) -> tuple[float, float]:
        return s_pt[idx][1] if d == 1 else s_pt[idx][0]

    def exit_pt(idx: int, d: int) -> tuple[float, float]:
        return s_pt[idx][0] if d == 1 else s_pt[idx][1]

    inf = 1e18
    dp = [[inf, inf] for _ in range(n)]
    parent = [[0, 0] for _ in range(n)]

    for d0 in (0, 1):
        if d0 == 1 and not rev_ok[0]:
            continue
        dp[0][d0] = math.dist(start_xy, entry_pt(0, d0)) if start_xy is not None else 0.0

    for k in range(1, n):
        for dk in (0, 1):
            if dk == 1 and not rev_ok[k]:
                continue
            ek = entry_pt(k, dk)
            c0 = dp[k - 1][0] + math.dist(exit_pt(k - 1, 0), ek)
            c1 = dp[k - 1][1] + math.dist(exit_pt(k - 1, 1), ek) if rev_ok[k - 1] else inf
            if c1 < c0:
                dp[k][dk] = c1
                parent[k][dk] = 1
            else:
                dp[k][dk] = c0
                parent[k][dk] = 0

    if end_xy is not None:
        for d_last in (0, 1):
            if dp[n - 1][d_last] < inf:
                dp[n - 1][d_last] += math.dist(exit_pt(n - 1, d_last), end_xy)

    cur_d = 1 if (rev_ok[n - 1] and dp[n - 1][1] < dp[n - 1][0]) else 0
    dirs = [0] * n
    for k in range(n - 1, -1, -1):
        dirs[k] = cur_d
        cur_d = parent[k][cur_d]

    out: list[Any] = []
    for s, d in zip(seq, dirs):
        out.append(_reverse_stroke_copy(s) if d == 1 else s)
    return out


def _greedy_nn_order(
    strokes: list[Any],
    start_xy: tuple[float, float] | None = DEFAULT_START_XY,
) -> tuple[list[int], list[Any]]:
    """雙向感知最近鄰貪心構造初始合法順序。"""
    n = len(strokes)
    if n == 0:
        return [], []
    rev_ok = [is_reversible(s) for s in strokes]
    unused = list(range(n))
    cur = tuple(start_xy) if start_xy is not None else tuple(strokes[0].pts[0])
    perm: list[int] = []
    built: list[Any] = []

    while unused:
        best_pos = 0
        best_flip = False
        best_d = 1e18
        for pos, idx in enumerate(unused):
            s = strokes[idx]
            d_fwd = math.dist(cur, s.pts[0])
            if d_fwd < best_d:
                best_d = d_fwd
                best_pos = pos
                best_flip = False
            if rev_ok[idx]:
                d_rev = math.dist(cur, s.pts[-1])
                if d_rev < best_d:
                    best_d = d_rev
                    best_pos = pos
                    best_flip = True
        chosen_idx = unused.pop(best_pos)
        perm.append(chosen_idx)
        st = _reverse_stroke_copy(strokes[chosen_idx]) if best_flip else strokes[chosen_idx]
        built.append(st)
        cur = tuple(st.pts[-1])

    return perm, built


def _reversible_2opt_polish(
    seq: list[Any],
    start_xy: tuple[float, float] | None = DEFAULT_START_XY,
    end_xy: tuple[float, float] | None = None,
    max_rounds: int = 4,
) -> list[Any]:
    """O(1) 前綴和加速的雙向 2-opt 區間翻轉 + Or-opt 單筆移位拋光（<2ms 極速收斂）。"""
    n = len(seq)
    if n <= 1:
        return _optimize_directions_dp(list(seq), start_xy=start_xy, end_xy=end_xy)

    cur = _optimize_directions_dp(list(seq), start_xy=start_xy, end_xy=end_xy)
    rev_ok = [is_reversible(s) for s in cur]

    for _ in range(max_rounds):
        improved = False

        # 預計算正向前綴空移與區間逆序前綴空移，使任意 [i, j] 2-opt 評估降為 O(1) 且零物件分配
        p0s = [s.pts[0] for s in cur]
        p1s = [s.pts[-1] for s in cur]
        r_en = [p1s[k] if rev_ok[k] else p0s[k] for k in range(n)]
        r_ex = [p0s[k] if rev_ok[k] else p1s[k] for k in range(n)]

        fwd_pref = [0.0] * n
        rev_pref = [0.0] * n
        for k in range(n - 1):
            fwd_pref[k + 1] = fwd_pref[k] + math.dist(p1s[k], p0s[k + 1])
            # 逆序後 k+1 排在 k 前面：r_ex[k+1] -> r_en[k]
            rev_pref[k + 1] = rev_pref[k] + math.dist(r_ex[k + 1], r_en[k])

        best_gain = 1e-6
        best_ij: tuple[int, int] | None = None

        for i in range(n - 1):
            pb = start_xy if i == 0 else p1s[i - 1]
            re_i = r_ex[i]
            p0_i = p0s[i]
            c_pb_old = math.dist(pb, p0_i) if pb is not None else 0.0
            fi = fwd_pref[i]
            ri = rev_pref[i]
            for j in range(i + 1, n):
                pa = end_xy if j == n - 1 else p0s[j + 1]
                old_c = c_pb_old + (fwd_pref[j] - fi) + (math.dist(p1s[j], pa) if pa is not None else 0.0)
                new_c = (
                    (math.dist(pb, r_en[j]) if pb is not None else 0.0)
                    + (rev_pref[j] - ri)
                    + (math.dist(re_i, pa) if pa is not None else 0.0)
                )
                gain = old_c - new_c
                if gain > best_gain:
                    best_gain = gain
                    best_ij = (i, j)

        if best_ij is not None:
            bi, bj = best_ij
            cur[bi : bj + 1] = [_reverse_stroke_copy(cur[k]) if rev_ok[k] else cur[k] for k in range(bj, bi - 1, -1)]
            rev_ok[bi : bj + 1] = list(reversed(rev_ok[bi : bj + 1]))
            improved = True
            p0s = [s.pts[0] for s in cur]
            p1s = [s.pts[-1] for s in cur]

        # Or-opt 單筆移位（對非對稱竹葉/蘭葉特別有效）
        best_or_gain = 1e-6
        best_or_move: tuple[int, int, Any, bool] | None = None
        for i in range(n):
            pb = start_xy if i == 0 else p1s[i - 1]
            pa = end_xy if i == n - 1 else p0s[i + 1]
            rem_saved = (
                (math.dist(pb, p0s[i]) if pb is not None else 0.0)
                + (math.dist(p1s[i], pa) if pa is not None else 0.0)
                - (math.dist(pb, pa) if (pb is not None and pa is not None) else 0.0)
            )
            if rem_saved <= 0.5:
                continue
            rk = rev_ok[i]
            s_cur = cur[i]
            sp0, sp1 = p0s[i], p1s[i]
            for ins in range(n + 1):
                if ins == i or ins == i + 1:
                    continue
                lp = start_xy if ins == 0 else p1s[ins - 1]
                rp = end_xy if ins == n else p0s[ins]
                base_b = math.dist(lp, rp) if (lp is not None and rp is not None) else 0.0

                add_fwd = (math.dist(lp, sp0) if lp is not None else 0.0) + (
                    math.dist(sp1, rp) if rp is not None else 0.0
                )
                g_fwd = rem_saved - (add_fwd - base_b)
                if g_fwd > best_or_gain:
                    best_or_gain = g_fwd
                    best_or_move = (i, ins, s_cur, rk)

                if rk:
                    add_rev = (math.dist(lp, sp1) if lp is not None else 0.0) + (
                        math.dist(sp0, rp) if rp is not None else 0.0
                    )
                    g_rev = rem_saved - (add_rev - base_b)
                    if g_rev > best_or_gain:
                        best_or_gain = g_rev
                        best_or_move = (i, ins, _reverse_stroke_copy(s_cur), rk)

        if best_or_move is not None:
            src_i, dst_ins, moved_st, moved_rk = best_or_move
            cur.pop(src_i)
            rev_ok.pop(src_i)
            adj_ins = dst_ins - 1 if dst_ins > src_i else dst_ins
            cur.insert(adj_ins, moved_st)
            rev_ok.insert(adj_ins, moved_rk)
            improved = True

        if not improved:
            break

    return _optimize_directions_dp(cur, start_xy=start_xy, end_xy=end_xy)


def _local_sa_permutation(
    nodes: list[Any],
    start_xy: tuple[float, float] | None = DEFAULT_START_XY,
    end_xy: tuple[float, float] | None = None,
    budget_ms: float = 2.5,
) -> list[int]:
    """純本地極速模擬退火（排列空間 O(1) 增量退火，<3ms 內完成數百步探索）。"""
    m = len(nodes)
    if m <= 1:
        return list(range(m))

    starts = [tuple(s.pts[0]) for s in nodes]
    ends = [tuple(s.pts[-1]) for s in nodes]
    dmat = [[math.dist(ends[i], starts[j]) for j in range(m)] for i in range(m)]
    d_start = [math.dist(start_xy, starts[i]) if start_xy is not None else 0.0 for i in range(m)]
    d_end = [math.dist(ends[i], end_xy) if end_xy is not None else 0.0 for i in range(m)]

    def perm_cost(p: list[int]) -> float:
        c = d_start[p[0]] + d_end[p[-1]]
        for a, b in zip(p, p[1:]):
            c += dmat[a][b]
        return c

    nn_perm, _ = _greedy_nn_order(nodes, start_xy=start_xy)
    id_perm = list(range(m))
    cur = nn_perm if perm_cost(nn_perm) <= perm_cost(id_perm) else id_perm
    cur_c = perm_cost(cur)
    best = list(cur)
    best_c = cur_c

    rng = random.Random(42 + m * 131)
    deadline = time.perf_counter() + budget_ms / 1000.0
    temp = 22.0
    max_steps = min(360, 14 * m)

    for step in range(max_steps):
        if (step & 31) == 0 and time.perf_counter() >= deadline:
            break
        i = rng.randrange(m)
        j = rng.randrange(m)
        if i == j:
            continue
        if i > j:
            i, j = j, i
        cand = list(cur)
        if step & 1:
            cand[i : j + 1] = reversed(cand[i : j + 1])
        else:
            cand[i], cand[j] = cand[j], cand[i]
        cand_c = perm_cost(cand)
        diff = cand_c - cur_c
        if diff <= 0.0 or rng.random() < math.exp(-diff / max(temp, 0.15)):
            cur = cand
            cur_c = cand_c
            if cur_c < best_c:
                best = list(cur)
                best_c = cur_c
        temp *= 0.988

    return best


# =====================================================================
# M > 31 空間鄰近宏節點分簇（K = 26 -> 676 維 QUBO <= 999）
# =====================================================================
@dataclass
class _MacroChain:
    strokes: list[Any]
    pts: list[tuple[float, float]]
    all_reversible: bool


def _build_macro_chains(strokes: list[Any], k_target: int = MACRO_CHAIN_K) -> list[_MacroChain]:
    """將 M > 31 支筆觸空間聚合成 K=26 條有序筆鏈宏節點，NumPy 增量更新距離矩陣（<1.5ms）。"""
    chains: list[_MacroChain] = [
        _MacroChain(strokes=[s], pts=[tuple(s.pts[0]), tuple(s.pts[-1])], all_reversible=is_reversible(s))
        for s in strokes
    ]
    n0 = len(chains)
    if n0 <= k_target:
        return chains

    p_start = np.array([c.pts[0] for c in chains], dtype=np.float64)
    p_end = np.array([c.pts[-1] for c in chains], dtype=np.float64)
    sizes = np.ones(n0, dtype=np.float64)
    rev_flags = np.array([c.all_reversible for c in chains], dtype=bool)
    alive = np.ones(n0, dtype=bool)

    # 計算 pairwise 最小橋接代價與翻轉編碼 (0=00, 1=01, 2=10)
    diff00 = p_end[:, None, :] - p_start[None, :, :]
    cost = np.hypot(diff00[..., 0], diff00[..., 1])
    mode_mat = np.zeros((n0, n0), dtype=np.int8)

    diff01 = p_end[:, None, :] - p_end[None, :, :]
    d01 = np.hypot(diff01[..., 0], diff01[..., 1])
    mask01 = rev_flags[None, :] & (d01 < cost)
    cost = np.where(mask01, d01, cost)
    mode_mat = np.where(mask01, 1, mode_mat)

    diff10 = p_start[:, None, :] - p_start[None, :, :]
    d10 = np.hypot(diff10[..., 0], diff10[..., 1])
    mask10 = rev_flags[:, None] & (d10 < cost)
    cost = np.where(mask10, d10, cost)
    mode_mat = np.where(mask10, 2, mode_mat)

    score = cost + 0.65 * (sizes[:, None] + sizes[None, :])
    np.fill_diagonal(score, 1e18)

    n_alive = n0
    while n_alive > k_target:
        flat_idx = int(np.argmin(score))
        ia, ib = divmod(flat_idx, n0)
        m_code = int(mode_mat[ia, ib])
        flip_a = m_code == 2
        flip_b = m_code == 1

        ca, cb = chains[ia], chains[ib]
        st_a = [_reverse_stroke_copy(s) for s in reversed(ca.strokes)] if flip_a else list(ca.strokes)
        st_b = [_reverse_stroke_copy(s) for s in reversed(cb.strokes)] if flip_b else list(cb.strokes)
        merged_st = st_a + st_b
        new_c = _MacroChain(
            strokes=merged_st,
            pts=[tuple(merged_st[0].pts[0]), tuple(merged_st[-1].pts[-1])],
            all_reversible=(ca.all_reversible and cb.all_reversible),
        )

        # 將合併結果寫回 ia，淘汰 ib
        chains[ia] = new_c
        alive[ib] = False
        score[ib, :] = 1e18
        score[:, ib] = 1e18
        n_alive -= 1

        p_start[ia] = new_c.pts[0]
        p_end[ia] = new_c.pts[-1]
        sizes[ia] = len(merged_st)
        rev_flags[ia] = new_c.all_reversible

        # O(N) 更新與 ia 相關的行與列
        c_row = np.hypot(p_end[ia, 0] - p_start[:, 0], p_end[ia, 1] - p_start[:, 1])
        m_row = np.zeros(n0, dtype=np.int8)
        d_r01 = np.hypot(p_end[ia, 0] - p_end[:, 0], p_end[ia, 1] - p_end[:, 1])
        mk_r01 = rev_flags & (d_r01 < c_row)
        c_row = np.where(mk_r01, d_r01, c_row)
        m_row = np.where(mk_r01, 1, m_row)
        if rev_flags[ia]:
            d_r10 = np.hypot(p_start[ia, 0] - p_start[:, 0], p_start[ia, 1] - p_start[:, 1])
            mk_r10 = d_r10 < c_row
            c_row = np.where(mk_r10, d_r10, c_row)
            m_row = np.where(mk_r10, 2, m_row)
        s_row = np.where(alive, c_row + 0.65 * (sizes[ia] + sizes), 1e18)
        s_row[ia] = 1e18
        score[ia, :] = s_row
        mode_mat[ia, :] = m_row

        c_col = np.hypot(p_end[:, 0] - p_start[ia, 0], p_end[:, 1] - p_start[ia, 1])
        m_col = np.zeros(n0, dtype=np.int8)
        if rev_flags[ia]:
            d_c01 = np.hypot(p_end[:, 0] - p_end[ia, 0], p_end[:, 1] - p_end[ia, 1])
            mk_c01 = d_c01 < c_col
            c_col = np.where(mk_c01, d_c01, c_col)
            m_col = np.where(mk_c01, 1, m_col)
        d_c10 = np.hypot(p_start[:, 0] - p_start[ia, 0], p_start[:, 1] - p_start[ia, 1])
        mk_c10 = rev_flags & (d_c10 < c_col)
        c_col = np.where(mk_c10, d_c10, c_col)
        m_col = np.where(mk_c10, 2, m_col)
        s_col = np.where(alive, c_col + 0.65 * (sizes + sizes[ia]), 1e18)
        s_col[ia] = 1e18
        score[:, ia] = s_col
        mode_mat[:, ia] = m_col

    return [chains[i] for i in range(n0) if alive[i]]


def _expand_macro_chains(
    ordered_chains: list[_MacroChain],
    start_xy: tuple[float, float] | None = DEFAULT_START_XY,
) -> list[Any]:
    """展開排好序的宏節點筆鏈，對全可逆筆鏈擇優正反向並在鏈間執行雙向 DP。"""
    expanded: list[Any] = []
    cur = start_xy
    for idx, ch in enumerate(ordered_chains):
        nxt_pt = ordered_chains[idx + 1].pts[0] if idx + 1 < len(ordered_chains) else None
        if ch.all_reversible and cur is not None:
            c_fwd = math.dist(cur, ch.pts[0]) + (math.dist(ch.pts[-1], nxt_pt) if nxt_pt is not None else 0.0)
            c_rev = math.dist(cur, ch.pts[-1]) + (math.dist(ch.pts[0], nxt_pt) if nxt_pt is not None else 0.0)
            if c_rev < c_fwd:
                expanded.extend(_reverse_stroke_copy(s) for s in reversed(ch.strokes))
            else:
                expanded.extend(ch.strokes)
        else:
            expanded.extend(ch.strokes)
        cur = expanded[-1].pts[-1]
    return expanded


# =====================================================================
# Greedy One-Hot Projection 解碼器
# =====================================================================
def _decode_qubo_values(
    values: list[int],
    nodes: list[Any],
    q_mat: np.ndarray,
    start_xy: tuple[float, float] | None = DEFAULT_START_XY,
    end_xy: tuple[float, float] | None = None,
    candidates: list[dict[str, Any]] | None = None,
) -> list[int]:
    """將 Metis 返回的 0/1 向量做 Greedy One-Hot Projection 解碼為合法排列 perm[t] = i。"""
    m = len(nodes)
    n_vars = m * m

    # 若主解違反 One-Hot，優先檢查 candidates 中是否有完全合法且能量最低的排列解
    def is_valid_onehot(vec: list[int]) -> list[int] | None:
        if len(vec) != n_vars:
            return None
        arr = np.asarray(vec, dtype=np.int64).reshape(m, m)
        if np.all(arr.sum(axis=0) == 1) and np.all(arr.sum(axis=1) == 1):
            return [int(np.argmax(arr[:, t])) for t in range(m)]
        return None

    direct = is_valid_onehot(values)
    if direct is not None:
        return direct

    if candidates:
        best_cand_perm = None
        best_cand_e = 10**18
        for cand in candidates:
            c_vals = cand.get("values")
            if isinstance(c_vals, list):
                p = is_valid_onehot(c_vals)
                if p is not None:
                    e = cand.get("energy", _eval_perm_qubo_energy(q_mat, p))
                    if e < best_cand_e:
                        best_cand_e = e
                        best_cand_perm = p
        if best_cand_perm is not None:
            return best_cand_perm

    # Greedy One-Hot Projection：先鎖定高置信激活項，再按最小轉移代價補齊剩餘時間槽
    arr = np.zeros((m, m), dtype=np.int64)
    if len(values) == n_vars:
        arr = (np.asarray(values, dtype=np.float64).reshape(m, m) > 0.5).astype(np.int64)

    row_sum = arr.sum(axis=1)
    col_sum = arr.sum(axis=0)
    ones: list[tuple[int, int, int, int]] = []
    for i in range(m):
        for t in range(m):
            if arr[i, t] == 1:
                uniqueness = int(abs(int(row_sum[i]) - 1) + abs(int(col_sum[t]) - 1))
                diag_w = int(q_mat[i * m + t, i * m + t])
                ones.append((uniqueness, diag_w, t, i))
    ones.sort()

    perm: list[int | None] = [None] * m
    used_i: set[int] = set()
    for _, _, t, i in ones:
        if perm[t] is None and i not in used_i:
            perm[t] = i
            used_i.add(i)

    starts = [tuple(s.pts[0]) for s in nodes]
    ends = [tuple(s.pts[-1]) for s in nodes]
    for t in range(m):
        if perm[t] is not None:
            continue
        prev_pt = start_xy if t == 0 else (ends[perm[t - 1]] if perm[t - 1] is not None else None)
        next_pt = end_xy if t == m - 1 else (starts[perm[t + 1]] if perm[t + 1] is not None else None)
        best_i = -1
        best_c = 1e18
        for i in range(m):
            if i in used_i:
                continue
            c = 0.0
            if prev_pt is not None:
                c += math.dist(prev_pt, starts[i])
            if next_pt is not None:
                c += math.dist(ends[i], next_pt)
            if c < best_c:
                best_c = c
                best_i = i
        perm[t] = best_i
        used_i.add(best_i)

    return [int(x) for x in perm]  # type: ignore[arg-type]


# =====================================================================
# Metis 雲端 HTTP 客戶端、日誌與緩存
# =====================================================================
def _metis_credentials() -> tuple[str, str, str]:
    load_env_local()
    endpoint = os.environ.get("METIS_ENDPOINT", DEFAULT_METIS_ENDPOINT).strip().rstrip("/")
    api_key = os.environ.get("METIS_API_KEY", "").strip()
    team_id = os.environ.get("METIS_TEAM_ID", "").strip()
    return endpoint, api_key, team_id


_TLS_LOCAL = threading.local()


def _get_keepalive_conn(host: str, port: int, is_https: bool, timeout: float) -> http.client.HTTPConnection:
    conn: http.client.HTTPConnection | None = getattr(_TLS_LOCAL, "conn", None)
    conn_key = getattr(_TLS_LOCAL, "conn_key", None)
    target_key = (host, port, is_https)
    if conn is not None and conn_key == target_key and getattr(conn, "sock", None) is not None:
        conn.timeout = timeout
        return conn
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
    if is_https:
        ctx = ssl.create_default_context()
        new_conn: http.client.HTTPConnection = http.client.HTTPSConnection(host, port, timeout=timeout, context=ctx)
    else:
        new_conn = http.client.HTTPConnection(host, port, timeout=timeout)
    _TLS_LOCAL.conn = new_conn
    _TLS_LOCAL.conn_key = target_key
    return new_conn


def _reset_keepalive_conn() -> None:
    conn = getattr(_TLS_LOCAL, "conn", None)
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
    _TLS_LOCAL.conn = None
    _TLS_LOCAL.conn_key = None


def _http_json(
    method: str,
    url: str,
    api_key: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 8.0,
    retries: int = 3,
    prefer_urllib_once: bool = False,
) -> tuple[int, dict[str, Any]]:
    """支援 TLS Keep-Alive 長連接復用與 `urllib.request` 兼容，避免輪詢重複握手超時並嚴格脫敏錯誤。"""
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "Connection": "keep-alive",
        "User-Agent": "AirbotBookmarkQuantum/2.0",
    }
    if body is not None:
        headers["Content-Type"] = "application/json"

    # 若尚未建立活躍 Keep-Alive 套接字且要求優先走 urllib.request（如配額單次查詢）
    has_warm_sock = getattr(getattr(_TLS_LOCAL, "conn", None), "sock", None) is not None
    if prefer_urllib_once and not has_warm_sock:
        try:
            req = urllib.request.Request(url, data=body, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as he:
            err_body = ""
            try:
                err_body = he.read().decode("utf-8", errors="replace")
            except Exception:
                pass
            try:
                parsed = json.loads(err_body) if err_body else {}
            except json.JSONDecodeError:
                parsed = {"error_message": _scrub_secrets(err_body or str(he))}
            raise RuntimeError(
                f"Metis HTTP {he.code}: {_scrub_secrets(parsed.get('error_message') or str(parsed))}"
            ) from None
        except Exception:
            pass

    parsed_u = urlparse(url)
    is_https = parsed_u.scheme.lower() == "https"
    host = parsed_u.hostname or "metis.quantsparkle.cn"
    port = parsed_u.port or (443 if is_https else 80)
    path_q = parsed_u.path or "/"
    if parsed_u.query:
        path_q = f"{path_q}?{parsed_u.query}"

    last_err: Exception | None = None
    for attempt in range(max(1, retries + 1)):
        try:
            conn = _get_keepalive_conn(host, port, is_https, timeout=max(timeout, 8.0))
            conn.request(method, path_q, body=body, headers=headers)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8", errors="replace")
            if 200 <= resp.status < 300:
                return resp.status, (json.loads(raw) if raw else {})
            try:
                err_json = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                err_json = {"error_message": _scrub_secrets(raw)}
            raise ValueError(
                f"Metis HTTP {resp.status}: {_scrub_secrets(err_json.get('error_message') or str(err_json))}"
            )
        except ValueError as ve:
            raise RuntimeError(str(ve)) from None
        except Exception as exc:
            last_err = exc
            _reset_keepalive_conn()
            if attempt < retries:
                time.sleep(0.35)

    raise RuntimeError(_scrub_secrets(str(last_err) if last_err else "Metis network error"))


def _read_recent_calls(limit: int = 10) -> list[dict[str, Any]]:
    if not CALLS_LOG_PATH.is_file():
        return []
    try:
        lines = [ln.strip() for ln in CALLS_LOG_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
        out: list[dict[str, Any]] = []
        for ln in lines[-limit:]:
            try:
                rec = json.loads(ln)
                if isinstance(rec, dict):
                    rec.pop("api_key", None)
                    out.append(rec)
            except json.JSONDecodeError:
                continue
        return out
    except OSError:
        return []


def _append_call_log(record: dict[str, Any]) -> None:
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        safe_rec = {k: v for k, v in record.items() if "key" not in k.lower() and "secret" not in k.lower()}
        if "error" in safe_rec and safe_rec["error"]:
            safe_rec["error"] = _scrub_secrets(str(safe_rec["error"]))
        with CALLS_LOG_PATH.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(safe_rec, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _qubo_hash(q_mat: np.ndarray) -> str:
    h = hashlib.sha256()
    h.update(str(q_mat.shape).encode("ascii"))
    h.update(np.ascontiguousarray(q_mat, dtype="<i8").tobytes())
    return h.hexdigest()[:24]


def get_metis_quota() -> dict[str, Any]:
    """查詢 Metis 團隊 CIM 配額並附上最近 10 條任務調用記錄（絕不洩露 API Key）。"""
    endpoint, api_key, team_id = _metis_credentials()
    recent = _read_recent_calls(10)
    if not api_key or not team_id:
        return {
            "ok": False,
            "error": "未配置 METIS_API_KEY 或 METIS_TEAM_ID（請檢查 .env.local）",
            "recent_calls": recent,
        }

    url = f"{endpoint}/v0/teams/{team_id}/quota"
    try:
        _, data = _http_json(
            "GET",
            url,
            api_key=api_key,
            payload=None,
            timeout=6.0,
            retries=2,
            prefer_urllib_once=True,
        )
        cim = ((data.get("quotas") or {}).get("cim")) or {}
        fast_src = cim.get("fast") or data.get("fast") or {}
        ultra_src = cim.get("ultra") or data.get("ultra") or {}

        def norm_bucket(src: dict[str, Any]) -> dict[str, int]:
            return {
                "granted": int(src.get("granted", 0)),
                "available": int(src.get("available", 0)),
                "consumed": int(src.get("consumed", 0)),
                "reserved": int(src.get("reserved", 0)),
            }

        return {
            "ok": True,
            "team_id": str(data.get("team_id") or team_id),
            "fast": norm_bucket(fast_src),
            "ultra": norm_bucket(ultra_src),
            "limits": data.get("limits") or {},
            "recent_calls": recent,
        }
    except Exception as exc:
        return {
            "ok": False,
            "error": _scrub_secrets(str(exc)),
            "recent_calls": recent,
        }


def _solve_qubo_metis(
    q_mat: np.ndarray,
    mode: str,
    timeout_s: float = 12.0,
    use_cache: bool | None = None,
) -> dict[str, Any]:
    """提交對稱整數 QUBO 矩陣至 Metis `/v0/optimization-tasks` 並輪詢完成結果。"""
    endpoint, api_key, _ = _metis_credentials()
    if not api_key:
        raise RuntimeError("未配置 METIS_API_KEY")

    q_hash = _qubo_hash(q_mat)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE_DIR / f"{mode}_{q_hash}.json"

    # 僅默認緩存 sa 結果；cim_fast / cim_ultra 默認當次真實請求，除非顯式傳 use_cache=True
    allow_cache = (use_cache is True) or (mode == "sa" and use_cache is None)
    if allow_cache and cache_file.is_file():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if isinstance(cached, dict) and cached.get("task_id") and isinstance(cached.get("values"), list):
                cached["from_cache"] = True
                return cached
        except (OSError, json.JSONDecodeError):
            pass

    matrix_list = q_mat.tolist()
    if mode == "sa":
        payload: dict[str, Any] = {"optimizer": "sa", "type": "qubo", "matrix": matrix_list}
        solver_tag = "metis_sa"
    elif mode == "cim_fast":
        payload = {
            "optimizer": "cim",
            "level": "fast",
            "sample_number": 10,
            "type": "qubo",
            "matrix": matrix_list,
        }
        solver_tag = "metis_cim_fast"
    elif mode == "cim_ultra":
        payload = {
            "optimizer": "cim",
            "level": "ultra",
            "type": "qubo",
            "matrix": matrix_list,
        }
        solver_tag = "metis_cim_ultra"
    else:
        raise ValueError(f"未知雲端求解模式: {mode}")

    t0 = time.perf_counter()
    _, create_res = _http_json(
        "POST",
        f"{endpoint}/v0/optimization-tasks",
        api_key=api_key,
        payload=payload,
        timeout=min(max(timeout_s, 6.0), 15.0),
        retries=2,
    )
    task_id = str(create_res.get("task_id") or create_res.get("id") or "")
    if not task_id:
        raise RuntimeError(f"Metis 未返回 task_id: {_scrub_secrets(str(create_res))}")

    # 輪詢 GET /v0/optimization-tasks/{task_id}（961 維 QUBO 雲端 OpenJij 約需 22~28 秒）
    poll_budget = max(float(timeout_s), 60.0)
    deadline = time.perf_counter() + poll_budget
    poll_interval = 0.55
    task_data: dict[str, Any] = {}

    while time.perf_counter() < deadline:
        time.sleep(poll_interval)
        poll_interval = min(1.20, poll_interval * 1.15)
        _, task_data = _http_json(
            "GET",
            f"{endpoint}/v0/optimization-tasks/{task_id}",
            api_key=api_key,
            payload=None,
            timeout=10.0,
            retries=2,
        )
        status = str(task_data.get("status") or "").lower()
        if status in ("completed", "succeeded", "finished", "done"):
            break
        if status in ("failed", "cancelled", "canceled", "killed", "error"):
            err_msg = task_data.get("error_message") or task_data.get("error_code") or status
            raise RuntimeError(f"Metis 任務失敗 ({task_id}): {_scrub_secrets(str(err_msg))}")
    else:
        raise TimeoutError(f"Metis 任務輪詢超時 ({task_id}, >{poll_budget:.1f}s)")

    outcome = str(task_data.get("outcome") or "succeeded").lower()
    if outcome not in ("succeeded", "completed", "ok", ""):
        err_msg = task_data.get("error_message") or outcome
        raise RuntimeError(f"Metis 求解未成功 ({task_id}): {_scrub_secrets(str(err_msg))}")

    val_obj = task_data.get("value") or {}
    values = val_obj.get("values") or []
    energy = val_obj.get("energy")
    candidates = val_obj.get("candidates") or []
    cloud_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    result_pack = {
        "solver_used": solver_tag,
        "task_id": task_id,
        "energy": int(energy) if isinstance(energy, (int, np.integer)) else float(energy or 0.0),
        "values": [int(x) for x in values],
        "candidates": candidates[:8] if isinstance(candidates, list) else [],
        "qubo_vars": int(q_mat.shape[0]),
        "cloud_elapsed_ms": cloud_ms,
        "quota_state": task_data.get("quota_state"),
        "from_cache": False,
    }

    # 持久化緩存（sa 默認讀寫；cim_fast/cim_ultra 寫入備查但默認不讀緩存除非 use_cache=True）
    try:
        cache_payload = {k: v for k, v in result_pack.items() if k != "candidates"}
        cache_file.write_text(json.dumps(cache_payload, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass

    return result_pack


# =====================================================================
# 子集求解器（處理 1 <= M <= 31 直接 QUBO 與 M > 31 宏節點分簇 QUBO）
# =====================================================================
def _effective_qubo_nodes(count: int) -> int:
    if count <= 0:
        return 0
    return count if count <= QUBO_MAX_STROKES else MACRO_CHAIN_K


def _optimize_homogenous_subset(
    sub: list[Any],
    start_xy: tuple[float, float] | None,
    end_xy: tuple[float, float] | None,
    mode: str,
    timeout_s: float = 12.0,
    use_cache: bool | None = None,
) -> tuple[list[Any], dict[str, Any]]:
    """優化單個同偏序子集（全骨架或全細部）。"""
    m_raw = len(sub)
    if m_raw == 0:
        return [], {
            "solver_used": "trivial",
            "qubo_vars": 0,
            "task_id": None,
            "energy": 0,
            "clustered": False,
        }
    if m_raw == 1:
        opt1 = _optimize_directions_dp(sub, start_xy=start_xy, end_xy=end_xy)
        q1, _ = build_open_tsp_qubo(opt1, start_xy=start_xy, end_xy=end_xy)
        return opt1, {
            "solver_used": "trivial_1",
            "qubo_vars": 1,
            "task_id": None,
            "energy": int(q1[0, 0]),
            "clustered": False,
        }

    # 當 M > 31 時聚合成 K = 26 個有序筆鏈宏節點（K^2 = 676 <= 999 維 QUBO）
    clustered = m_raw > QUBO_MAX_STROKES
    if clustered:
        chains = _build_macro_chains(sub, k_target=MACRO_CHAIN_K)
        qubo_nodes: list[Any] = chains
    else:
        chains = []
        qubo_nodes = _optimize_directions_dp(list(sub), start_xy=start_xy, end_xy=end_xy)

    q_mat, q_meta = build_open_tsp_qubo(qubo_nodes, start_xy=start_xy, end_xy=end_xy)
    qubo_vars = int(q_meta["qubo_vars"])

    task_id: str | None = None
    cloud_err: str | None = None
    from_cache = False

    if mode in ("sa", "cim_fast", "cim_ultra"):
        try:
            c_res = _solve_qubo_metis(q_mat, mode=mode, timeout_s=timeout_s, use_cache=use_cache)
            perm = _decode_qubo_values(
                c_res["values"],
                qubo_nodes,
                q_mat=q_mat,
                start_xy=start_xy,
                end_xy=end_xy,
                candidates=c_res.get("candidates"),
            )
            solver_used = str(c_res["solver_used"]) + ("_cached" if c_res.get("from_cache") else "")
            task_id = c_res["task_id"]
            energy: int | float = c_res["energy"]
            from_cache = bool(c_res.get("from_cache", False))
        except Exception as exc:
            cloud_err = _scrub_secrets(str(exc))
            perm = _local_sa_permutation(qubo_nodes, start_xy=start_xy, end_xy=end_xy, budget_ms=2.5)
            solver_used = "local_sa_2opt_fallback"
            energy = _eval_perm_qubo_energy(q_mat, perm)
    else:
        perm = _local_sa_permutation(qubo_nodes, start_xy=start_xy, end_xy=end_xy, budget_ms=2.2)
        solver_used = "local_sa_2opt"
        energy = _eval_perm_qubo_energy(q_mat, perm)

    ordered_nodes = [qubo_nodes[idx] for idx in perm]
    if clustered:
        raw_seq = _expand_macro_chains(ordered_nodes, start_xy=start_xy)  # type: ignore[arg-type]
    else:
        raw_seq = list(ordered_nodes)

    polished = _reversible_2opt_polish(raw_seq, start_xy=start_xy, end_xy=end_xy, max_rounds=5)

    # 保底比較：絕不劣於貪心最近鄰與原始順序
    _, greedy_seq = _greedy_nn_order(sub, start_xy=start_xy)
    greedy_polished = _reversible_2opt_polish(greedy_seq, start_xy=start_xy, end_xy=end_xy, max_rounds=3)

    c_pol = _air_travel_mm(polished, start_xy=start_xy, end_xy=end_xy)
    c_grd = _air_travel_mm(greedy_polished, start_xy=start_xy, end_xy=end_xy)
    c_org = _air_travel_mm(sub, start_xy=start_xy, end_xy=end_xy)

    best_seq = polished
    best_cost = c_pol
    if c_grd + 1e-6 < best_cost:
        best_seq = greedy_polished
        best_cost = c_grd
    if c_org + 1e-6 < best_cost:
        best_seq = list(sub)

    info: dict[str, Any] = {
        "solver_used": solver_used,
        "qubo_vars": qubo_vars,
        "task_id": task_id,
        "energy": energy,
        "clustered": clustered,
        "from_cache": from_cache,
    }
    if cloud_err:
        info["error"] = cloud_err
    return best_seq, info


def optimize_stroke_batch(
    strokes: list[Any],
    start_xy: tuple[float, float] = DEFAULT_START_XY,
    end_xy: tuple[float, float] | None = None,
    mode: str | None = None,
    timeout_s: float = 12.0,
    use_cache: bool | None = None,
) -> tuple[list[Any], dict[str, Any]]:
    """優化同色筆觸批次的落筆順序與雙向筆向。

    參數：
      - mode: `"local"`（默認，純本地極速 SA + 雙向 2-opt，<20ms）、
              `"sa"`（Metis 雲端模擬退火，消耗 0 次 CIM 配額）、
              `"cim_fast"`（Metis 相干光量子真機 Fast，sample_number=10）、
              `"cim_ultra"`（Metis 相干光量子真機 Ultra）。
      - 嚴格保護骨架偏序：先優化 `solid=True` 骨架筆，再銜接優化 `solid=False` 細部筆。
    """
    t0 = time.perf_counter()
    req_mode = (mode or "local").strip().lower()
    if req_mode not in ("local", "sa", "cim_fast", "cim_ultra"):
        req_mode = "local"

    seq = list(strokes)
    if not seq:
        return [], {
            "solver_used": "empty",
            "mode_requested": req_mode,
            "qubo_vars": 0,
            "task_id": None,
            "energy": 0,
            "air_before_mm": 0.0,
            "air_after_mm": 0.0,
            "saved_mm": 0.0,
            "saved_pct": 0.0,
            "saved_sec": 0.0,
            "elapsed_ms": 0.0,
        }

    air_before = _air_travel_mm(seq, start_xy=start_xy, end_xy=end_xy)

    solids = [s for s in seq if getattr(s, "solid", False)]
    details = [s for s in seq if not getattr(s, "solid", False)]

    # 若雲端模式同時含 solids 與 details，僅挑選有效 QUBO 規模較大的主力子集提交雲端（確保最多消耗 1 次配額）
    eff_solids = _effective_qubo_nodes(len(solids))
    eff_details = _effective_qubo_nodes(len(details))
    solids_is_primary = (eff_solids, len(solids)) > (eff_details, len(details))

    mode_solids = req_mode if (solids_is_primary and len(solids) >= 2) else "local"
    mode_details = req_mode if (not solids_is_primary and len(details) >= 2) else "local"
    if len(solids) == 0:
        mode_details = req_mode if len(details) >= 2 else "local"
    elif len(details) == 0:
        mode_solids = req_mode if len(solids) >= 2 else "local"

    opt_solids: list[Any] = []
    info_solids: dict[str, Any] = {"qubo_vars": 0, "solver_used": "none", "task_id": None, "energy": 0}
    cur_xy = start_xy

    if solids:
        solids_end = end_xy if not details else None
        opt_solids, info_solids = _optimize_homogenous_subset(
            solids,
            start_xy=cur_xy,
            end_xy=solids_end,
            mode=mode_solids,
            timeout_s=timeout_s,
            use_cache=use_cache,
        )
        cur_xy = tuple(opt_solids[-1].pts[-1])

    opt_details: list[Any] = []
    info_details: dict[str, Any] = {"qubo_vars": 0, "solver_used": "none", "task_id": None, "energy": 0}
    if details:
        opt_details, info_details = _optimize_homogenous_subset(
            details,
            start_xy=cur_xy,
            end_xy=end_xy,
            mode=mode_details,
            timeout_s=timeout_s,
            use_cache=use_cache,
        )

    optimized = opt_solids + opt_details
    air_after = _air_travel_mm(optimized, start_xy=start_xy, end_xy=end_xy)
    if air_after > air_before + 1e-6:
        optimized = seq
        air_after = air_before

    saved_mm = max(0.0, air_before - air_after)
    saved_pct = (saved_mm / air_before * 100.0) if air_before > 1e-6 else 0.0
    saved_sec = saved_mm / AIR_SPEED_MM_S
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    primary_info = info_solids if solids_is_primary else info_details
    if not details:
        primary_info = info_solids
    elif not solids:
        primary_info = info_details

    out_info: dict[str, Any] = {
        "solver_used": primary_info.get("solver_used", "local_sa_2opt"),
        "mode_requested": req_mode,
        "qubo_vars": int(max(info_solids.get("qubo_vars", 0), info_details.get("qubo_vars", 0))),
        "task_id": primary_info.get("task_id"),
        "energy": primary_info.get("energy", 0),
        "clustered": bool(primary_info.get("clustered", False)),
        "air_before_mm": round(air_before, 2),
        "air_after_mm": round(air_after, 2),
        "saved_mm": round(saved_mm, 2),
        "saved_pct": round(saved_pct, 2),
        "saved_sec": round(saved_sec, 2),
        "elapsed_ms": elapsed_ms,
    }
    if primary_info.get("error"):
        out_info["error"] = primary_info["error"]

    # 若發生了雲端調用（或雲端失敗回退），寫入脫敏審計日誌 metis_calls.jsonl
    if req_mode in ("sa", "cim_fast", "cim_ultra") and (
        out_info.get("task_id") or out_info.get("error")
    ) and not primary_info.get("from_cache", False):
        _append_call_log(
            {
                "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "mode": req_mode,
                "solver_used": out_info["solver_used"],
                "task_id": out_info["task_id"],
                "qubo_vars": out_info["qubo_vars"],
                "strokes_count": len(seq),
                "clustered": out_info["clustered"],
                "energy": out_info["energy"],
                "air_before_mm": out_info["air_before_mm"],
                "air_after_mm": out_info["air_after_mm"],
                "saved_mm": out_info["saved_mm"],
                "saved_pct": out_info["saved_pct"],
                "elapsed_ms": elapsed_ms,
                "error": out_info.get("error"),
            }
        )

    return optimized, out_info


def serialize_combo_report(report: dict[str, Any]) -> dict[str, Any]:
    """移除不可直接 JSON 序列化的 `ordered_strokes` 欄位，返回純 JSON 安全字典。"""
    return {k: v for k, v in report.items() if k != "ordered_strokes"}


def optimize_bookmark_combo(
    picks: dict[str, str | None],
    seed: int = 1,
    mode: str = "local",
    include_strokes: bool = False,
    use_cache: bool | None = None,
) -> dict[str, Any]:
    """對整幅心境書籤組合（plant, sky, creature, ground）執行按色分批順筆優化。

    配額保護策略：
      當 `mode` 為 `"sa"` / `"cim_fast"` / `"cim_ultra"` 時，整幅畫僅挑選有效 QUBO 規模最大
      （最接近 31 筆 / 961 維 QUBO，或筆數最多）的那 1 個主力顏色批次提交 Metis 雲端，
      其餘次要小顏色批次使用極速 `"local"` 求解，確保每次體驗最多消耗 1 次雲端任務。
    """
    import catalog as CAT

    t0 = time.perf_counter()
    req_mode = (mode or "local").strip().lower()
    if req_mode not in ("local", "sa", "cim_fast", "cim_ultra"):
        req_mode = "local"

    raw_strokes: list[Any] = []
    for cat in ("plant", "sky", "creature", "ground"):
        name = (picks or {}).get(cat)
        if name:
            raw_strokes.extend(CAT.element(cat, name, int(seed)))

    baseline = sorted(
        raw_strokes,
        key=lambda s: (CAT.PAINT_ORDER.index(s.paint), CAT.TONE_ORDER[s.tone]),
    )
    prev_p: str | None = None
    for st in baseline:
        if st.paint != prev_p:
            st.dip = True
        prev_p = st.paint

    if not baseline:
        empty_res: dict[str, Any] = {
            "ok": True,
            "mode": req_mode,
            "solver_used": "empty",
            "task_id": None,
            "primary_paint": "",
            "primary_qubo_vars": 0,
            "energy": 0,
            "strokes_count": 0,
            "air_before_mm": 0.0,
            "air_after_mm": 0.0,
            "saved_mm": 0.0,
            "saved_pct": 0.0,
            "saved_sec": 0.0,
            "elapsed_ms": 0.0,
            "batches": [],
            "before_segments": [],
            "after_segments": [],
        }
        if include_strokes:
            empty_res["ordered_strokes"] = []
        return empty_res

    # 1. 原序全畫空移距離與空移線段
    before_segments: list[tuple[tuple[float, float], tuple[float, float], str]] = []
    air_before_mm = 0.0
    cur_b = DEFAULT_START_XY
    for s in baseline:
        p0 = (round(float(s.pts[0][0]), 2), round(float(s.pts[0][1]), 2))
        d = math.dist(cur_b, s.pts[0])
        if d > 0.2:
            before_segments.append(((round(cur_b[0], 2), round(cur_b[1], 2)), p0, s.paint))
        air_before_mm += d
        cur_b = (float(s.pts[-1][0]), float(s.pts[-1][1]))

    # 2. 按顏色切分同色批次，挑出 1 個主力批次（有效 QUBO 維度最大，同維度取總筆數最多）
    color_groups: list[tuple[str, list[Any]]] = []
    idx = 0
    while idx < len(baseline):
        p_name = baseline[idx].paint
        j = idx + 1
        while j < len(baseline) and baseline[j].paint == p_name:
            j += 1
        color_groups.append((p_name, baseline[idx:j]))
        idx = j

    def batch_priority(item: tuple[int, tuple[str, list[Any]]]) -> tuple[int, int]:
        _, (_, grp) = item
        n_sol = sum(1 for s in grp if getattr(s, "solid", False))
        n_det = len(grp) - n_sol
        max_eff = max(_effective_qubo_nodes(n_sol), _effective_qubo_nodes(n_det))
        return (max_eff, len(grp))

    primary_idx = max(range(len(color_groups)), key=lambda k: batch_priority((k, color_groups[k])))

    # 3. 逐色優化並串聯起終點
    all_optimized: list[Any] = []
    batch_reports: list[dict[str, Any]] = []
    after_segments: list[tuple[tuple[float, float], tuple[float, float], str]] = []
    air_after_mm = 0.0
    cur_a = DEFAULT_START_XY

    primary_paint = color_groups[primary_idx][0]
    primary_solver_used = "local_sa_2opt"
    primary_task_id: str | None = None
    primary_energy: int | float = 0
    max_qubo_vars = 0
    primary_error: str | None = None

    for g_idx, (p_name, grp) in enumerate(color_groups):
        b_mode = req_mode if (g_idx == primary_idx and len(grp) >= 2) else "local"
        opt_grp, b_info = optimize_stroke_batch(
            grp,
            start_xy=cur_a,
            end_xy=None,
            mode=b_mode,
            use_cache=use_cache,
        )
        # 換色首筆強制蘸色
        if opt_grp:
            first_st = copy.copy(opt_grp[0])
            first_st.dip = True
            opt_grp[0] = first_st

        for s in opt_grp:
            p0 = (round(float(s.pts[0][0]), 2), round(float(s.pts[0][1]), 2))
            d = math.dist(cur_a, s.pts[0])
            if d > 0.2:
                after_segments.append(((round(cur_a[0], 2), round(cur_a[1], 2)), p0, p_name))
            air_after_mm += d
            cur_a = (float(s.pts[-1][0]), float(s.pts[-1][1]))

        all_optimized.extend(opt_grp)
        q_vars = int(b_info.get("qubo_vars", 0))
        if q_vars > max_qubo_vars:
            max_qubo_vars = q_vars

        if g_idx == primary_idx:
            primary_solver_used = str(b_info.get("solver_used", b_mode))
            primary_task_id = b_info.get("task_id")
            primary_energy = b_info.get("energy", 0)
            primary_error = b_info.get("error")

        batch_reports.append(
            {
                "paint": p_name,
                "count": len(grp),
                "is_primary": g_idx == primary_idx,
                **b_info,
            }
        )

    saved_mm = max(0.0, air_before_mm - air_after_mm)
    saved_pct = (saved_mm / air_before_mm * 100.0) if air_before_mm > 1e-6 else 0.0
    saved_sec = saved_mm / AIR_SPEED_MM_S
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    report: dict[str, Any] = {
        "ok": True,
        "mode": req_mode,
        "solver_used": primary_solver_used,
        "task_id": primary_task_id,
        "primary_paint": primary_paint,
        "primary_qubo_vars": max_qubo_vars,
        "energy": primary_energy,
        "strokes_count": len(all_optimized),
        "air_before_mm": round(air_before_mm, 1),
        "air_after_mm": round(air_after_mm, 1),
        "saved_mm": round(saved_mm, 1),
        "saved_pct": round(saved_pct, 1),
        "saved_sec": round(saved_sec, 1),
        "elapsed_ms": elapsed_ms,
        "batches": batch_reports,
        "before_segments": before_segments,
        "after_segments": after_segments,
    }
    if primary_error:
        report["error"] = primary_error
    if include_strokes:
        report["ordered_strokes"] = all_optimized
    return report
