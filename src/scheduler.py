"""即答即畫的作畫調度（單支筆 + Metis 量子順筆優化）。

規則：
  1. 觀眾答完一道畫面題，該元素的筆觸立刻進入待畫池；機器人空閒就馬上開畫。
  2. 機器人每畫完一筆就看一眼待畫池：
     - 手上的顏色在池裡還有 → 繼續畫這個顏色（不洗筆）；
     - 沒有了 → 洗筆，換成池裡『最淺』的顏色（同色內先淡後濃）。
  3. 當同色待畫筆觸數 >= 3 且開啟量子優化時，自動對該同色子池建立 QUBO / 順筆批次重排
     （若觀眾新答題使該色池發生變化或剛換色，自動重新排程），大幅縮短抬筆空移距離。
"""
import math

from catalog import PAINT_ORDER, TONE_ORDER, element

try:
    from quantum_optimizer import optimize_stroke_batch
except ImportError:
    optimize_stroke_batch = None

SPEED, HOP, DIP, WASH = 25.0, 0.8, 2.0, 20.0      # mm/s、每筆抬落、蘸色、洗筆（秒，待實機標定）
DEFAULT_START_XY = (27.25, 165.0)


def stroke_time(s):
    return sum(math.dist(a, b) for a, b in zip(s.pts, s.pts[1:])) / SPEED + HOP + (DIP if s.dip else 0)


def _greedy_stroke_batch(strokes, start_xy=DEFAULT_START_XY):
    """當 quantum_optimizer 尚未就緒時，以起終點貪心最近鄰作為零依賴兜底。"""
    seq = list(strokes)
    if len(seq) <= 1:
        return seq, {"air_before_mm": 0.0, "air_after_mm": 0.0, "saved_mm": 0.0, "solver_used": "greedy_fallback"}

    cur = tuple(start_xy)
    air_before = 0.0
    for s in seq:
        air_before += math.dist(cur, s.pts[0])
        cur = s.pts[-1]

    # 按濃淡分層內做貪心最近鄰，兼顧水彩先淡後濃規則
    ordered = []
    cur = tuple(start_xy)
    air_after = 0.0
    tones = sorted({TONE_ORDER[s.tone] for s in seq})
    for t_ord in tones:
        rem = [s for s in seq if TONE_ORDER[s.tone] == t_ord]
        while rem:
            best_i = min(range(len(rem)), key=lambda i: math.dist(cur, rem[i].pts[0]))
            s = rem.pop(best_i)
            air_after += math.dist(cur, s.pts[0])
            cur = s.pts[-1]
            ordered.append(s)

    if air_after > air_before:
        ordered = seq
        air_after = air_before
    saved = max(0.0, air_before - air_after)
    return ordered, {
        "air_before_mm": round(air_before, 2),
        "air_after_mm": round(air_after, 2),
        "saved_mm": round(saved, 2),
        "solver_used": "greedy_fallback",
    }


def _run_optimize_batch(strokes, start_xy=DEFAULT_START_XY, mode="local"):
    fn = optimize_stroke_batch
    if fn is None:
        try:
            from quantum_optimizer import optimize_stroke_batch as fn  # noqa: WPS433
        except ImportError:
            fn = None
    if fn is not None:
        try:
            ordered, info = fn(strokes, start_xy=start_xy, end_xy=None, mode=mode)
            if ordered and len(ordered) == len(strokes):
                return list(ordered), (info or {})
        except Exception:
            pass
    return _greedy_stroke_batch(strokes, start_xy=start_xy)


class Scheduler:
    def __init__(self, use_quantum=True, quantum_mode="local"):
        self.pool = []            # 待畫筆觸
        self.brush = None         # 筆上目前的顏色
        self.done = []
        self.use_quantum = bool(use_quantum)
        self.quantum_mode = quantum_mode
        self.last_xy = DEFAULT_START_XY
        self.quantum_stats = {
            "saved_mm": 0.0,
            "air_before_mm": 0.0,
            "air_after_mm": 0.0,
            "batches": 0,
        }
        self._ordered_queue = []
        self._ordered_paint = None
        self._ordered_ids = frozenset()

    def add(self, cat, name, seed=0):
        """觀眾答完一道畫面題時呼叫。"""
        self.pool += element(cat, name, seed)

    def _pop_from_pool(self, st):
        for idx, item in enumerate(self.pool):
            if item is st:
                self.pool.pop(idx)
                return
        self.pool.remove(st)

    def next_stroke(self):
        """機器人畫完一筆後呼叫，取下一筆；回傳 (筆, 是否需要先洗筆)。池空回傳 (None, False)。"""
        if not self.pool:
            self._ordered_queue.clear()
            self._ordered_paint = None
            self._ordered_ids = frozenset()
            return None, False

        same = [s for s in self.pool if s.paint == self.brush]
        wash = not same
        if wash:
            target_paint = min(self.pool, key=lambda s: (PAINT_ORDER.index(s.paint), TONE_ORDER[s.tone])).paint
            same_strokes = [s for s in self.pool if s.paint == target_paint]
        else:
            target_paint = self.brush
            same_strokes = same

        if self.use_quantum:
            cur_ids = frozenset(id(s) for s in same_strokes)
            queue_valid = (
                not wash
                and self._ordered_paint == target_paint
                and bool(self._ordered_queue)
                and cur_ids == self._ordered_ids
            )
            if not queue_valid:
                if len(same_strokes) >= 3:
                    baseline = sorted(same_strokes, key=lambda s: (PAINT_ORDER.index(s.paint), TONE_ORDER[s.tone]))
                    ordered, info = _run_optimize_batch(baseline, start_xy=self.last_xy, mode=self.quantum_mode)
                    # 用重排結果替換池內對應同色筆觸（保持 self.pool 長度與外部引用一致）
                    other = [s for s in self.pool if id(s) not in cur_ids]
                    self.pool[:] = other + ordered
                    self._ordered_queue = list(ordered)
                    self._ordered_paint = target_paint
                    self.quantum_stats["air_before_mm"] = round(
                        self.quantum_stats["air_before_mm"] + float(info.get("air_before_mm", 0.0)), 2
                    )
                    self.quantum_stats["air_after_mm"] = round(
                        self.quantum_stats["air_after_mm"] + float(info.get("air_after_mm", 0.0)), 2
                    )
                    self.quantum_stats["saved_mm"] = round(
                        self.quantum_stats["saved_mm"] + float(info.get("saved_mm", 0.0)), 2
                    )
                    self.quantum_stats["batches"] += 1
                else:
                    self._ordered_queue.clear()
                    self._ordered_paint = None
                    self._ordered_ids = frozenset()

            if self._ordered_queue:
                st = self._ordered_queue.pop(0)
                self._pop_from_pool(st)
                self._ordered_ids = frozenset(id(s) for s in self._ordered_queue)
            else:
                st = min(same_strokes, key=lambda s: (PAINT_ORDER.index(s.paint), TONE_ORDER[s.tone]))
                self._pop_from_pool(st)
        else:
            st = min(same_strokes, key=lambda s: (PAINT_ORDER.index(s.paint), TONE_ORDER[s.tone]))
            self._pop_from_pool(st)

        if wash:
            st.dip = True
            self.brush = st.paint
        if st.pts:
            self.last_xy = tuple(st.pts[-1])
        self.done.append(st)
        return st, wash


def simulate(answers, read_s=7.0, think_s=9.0, entry_s=16.0, use_quantum=False):
    """answers: [(cat 或 None, name)]，依出題順序。回傳 (總時長秒, 洗筆次數, 第一筆開始秒)。"""
    t_answer, events = entry_s, []
    for cat, name in answers:
        t_answer += read_s + think_s
        if cat:
            events.append((t_answer, cat, name))
    sch, t, washes, first = Scheduler(use_quantum=use_quantum), 0.0, 0, None
    i = 0
    while True:
        while i < len(events) and events[i][0] <= t:
            sch.add(events[i][1], events[i][2], 1)
            i += 1
        st, wash = sch.next_stroke()
        if st is None:
            if i >= len(events):
                break
            t = events[i][0]
            continue
        if first is None:
            first = t
        if wash:
            washes += 1
            t += WASH
        t += stroke_time(st)
    return t, washes, first


if __name__ == "__main__":
    from itertools import product
    import quiz_data as Q
    rows = []
    for th, sets in Q.SETS.items():
        for qs in sets:
            ws, ts, fs = [], [], []
            for combo in product(range(4), repeat=4):
                k = iter(combo)
                ans = [(q["draw"], q["options"][next(k)][1]) if q["draw"] else (None, None) for q in qs["questions"]]
                t, w, f = simulate(ans)
                ts.append(t); ws.append(w); fs.append(f)
            ts.sort()
            rows.append((qs["title"], sum(ws) / len(ws), ts[128] / 60, fs[0]))
            print(f"{th}·{qs['title']}: 洗筆平均 {sum(ws) / len(ws):.1f} 次，全程中位 {ts[128] / 60:.1f} 分，"
                  f"第一筆在開始後 {fs[0]:.0f} 秒落下")
