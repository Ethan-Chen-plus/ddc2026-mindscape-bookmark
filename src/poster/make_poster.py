"""心境书签 · 易拉宝（80 x 200 cm，直式，简体中文终版 × 东方美术馆版式 × 真机平台 × DDC2026 官方标识）。

  cd bookmark_v2 && python poster/make_poster.py            # 默认 150 dpi，输出到 poster/
  python poster/make_poster.py --dpi 100                    # 文件较小

输出：
  心境书签_易拉宝_80x200cm_简中真机版.png   打印用（默认 150 dpi，4724 x 11811 px）
  心境书签_易拉宝_80x200cm_简中真机版.pdf   打印用（页面即 800 x 2000 mm）
  心境书签_易拉宝_预览.jpg                  小图，用来看排版
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "mi_printer"))

import layout as LY  # noqa: E402
import painter  # noqa: E402
from catalog import compose  # noqa: E402

W_MM, H_MM = 800, 2000
PAPER = (243, 237, 223)                   # 宣纸本色
INK = (36, 28, 22)                        # 浓墨
INK2 = (86, 72, 58)                       # 淡墨正文
INK3 = (138, 122, 102)                    # 落款灰褐
RED = (172, 42, 32)                       # 朱砂印红
TEAL = (52, 92, 106)                      # 石青点缀
LINE = (196, 176, 138)                    # 细金线


def _pick_font(candidates):
    for item in candidates:
        path = item[0] if isinstance(item, tuple) else item
        if Path(path).exists():
            return item
    raise FileNotFoundError(f"No font found among: {candidates}")


KAI = _pick_font([
    "C:/Windows/Fonts/STKAITI.TTF",
    "C:/Windows/Fonts/simkai.ttf",
    "/usr/share/fonts/truetype/arphic-bkai00mp/bkai00mp.ttf",
])
SERIF = _pick_font([
    ("C:/Windows/Fonts/NotoSerifSC-VF.ttf", None, 400),
    "C:/Windows/Fonts/STSONG.TTF",
    ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", 0),
])
SERIF_B = _pick_font([
    ("C:/Windows/Fonts/NotoSerifSC-VF.ttf", None, 700),
    "C:/Windows/Fonts/STSONG.TTF",
    ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 0),
])
SANS = _pick_font([
    ("C:/Windows/Fonts/NotoSansSC-VF.ttf", None, 400),
    "C:/Windows/Fonts/msyh.ttc",
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0),
])

# ---------------------------------------------------------------- 全部简体中文核心内容
HEADER = "DDC 2026 地瓜机器人黑客松 · Embodied+ 团队 · 具身心理沟通终端"
TITLE = "心境书签"
LEAD = [
    "实体水墨作为沟通第三载体",
    "一问一答之间安静蘸墨落笔",
    "深度对话落幕画作恰好收笔",
]                                         # 竖排，由右往左读

SEC1_TITLE = "当实体水墨作画，成为沟通的「第三载体」"
SEC1_BODY = (
    "「心境书签」是一台由地瓜 RDK 驱动七轴机械臂、现场实体水墨作画的具身心理沟通终端。"
    "直接面对面交流或直视屏幕，常让人因顾虑隐私而难以立刻放松；我们引入心理学「平行注意」机制，"
    "让手边机械臂蘸墨落笔的过程成为共同的物理焦点，自然卸下心防。当深度对话落幕的一刻，"
    "水墨画作恰好收笔，一旁同步打印一纸心理镜像与专属题诗便签，凝结为两份可触摸、可带走的实体信物。"
)

SEC2_TITLE = "端侧具身真机平台 × 光量子混合算力"
HW_CAPTION = "现场真机组成：地瓜 RDK S600 主机 · 12格调色盘 · 书签画板 · 腕部 D435i / 顶部 Gemini 336L · AIRBOT P7 与 G2P 握笔夹持"
TECH_PILLARS = [
    ("地瓜 RDK S600（32GB）", "端侧统筹双 3D 视觉标定、即答即画双缓冲调度与三端互动控制。", TEAL),
    ("AIRBOT P7 + G2P 夹爪", "七轴零空间 IK 握笔 0° 直夹，纸面倾角补偿与蘸墨洗笔全自动闭环。", TEAL),
    ("数耀量生 Metis 量子算力", "961 比特入锋保护 QUBO 优化走刀顺序，大幅缩减无效空中折返。", RED),
    ("Claude Opus 5.5 心理镜像诗笺", "捕捉潜台词落差，原创五七言绝句与七枚篆刻章推荐，即时出纸。", TEAL),
]
METRICS = [
    ("961 bit", "量子 QUBO 规划维度"),
    ("约 5 分钟", "单张对话作画耗时"),
    ("2,048 种", "东方水墨心象组合"),
    ("7 轴 · 双3D", "具身视觉运笔闭环"),
]

SEC3_TITLE = "现场欢迎体验 · 三步带走双份实体信物"
STEPS_3COL = [
    ("一", "择一意象入画", "选「行路・归处・相逢・观心」，首题选定即刻落笔。"),
    ("二", "第三载体共处", "无隐私压力回应六道情境隐喻，手边机械臂同步蘸墨顺笔。"),
    ("三", "双信物亲手盖章", "对话落幕画作收笔，领手绘书签与心理诗笺，亲手盖上朱砂印。"),
]

KEEPSAKES = [
    ("信物一 · 手绘水墨书签", "54.5 × 173 mm 楮皮纸真实水彩笔触，即答即画同步生长。"),
    ("信物二 · 心灵镜像诗笺", "专属心理侧写、原创题诗与红章推荐，相纸即时出纸。"),
]
SCENES = "适用场景：高校心理驿站 · 企业 EAP 减压角 · 独立书店 · 疗愈空间"
FOOTER_L1 = "Embodied+ 团队 · 中国科学院大学（陈可为 / 龙垭宇）"
FOOTER_L2 = "地瓜 RDK S600 · AIRBOT P7 · Metis 量子混合算力"

HERO = dict(sky="夕陽", plant="竹", creature="燕子", ground="小舟", seed=4)
SAMPLE = dict(sky="新月", plant="蘭", creature="螢火", ground="小橋", seed=3)
SAMPLE_NOTE = {
    "評語": (
        "一個人的屋子很靜，你先坐下來，聽一會兒這份安靜；門口那盞燈，卻還留給晚歸的人。"
        "像那盆不聲不響開了的蘭，你的牽掛也是輕輕的。"
    ),
    "詩體": "五言",
    "詩": ["新月照蘭影", "一燈候晚人"],
    "印章": "隨緣",
    "推薦理由": "願你鬆手的時候一身輕",
}
SAMPLE_THEME = "歸處"


# ---------------------------------------------------------------- 绘制引擎
class Poster:
    def __init__(self, dpi):
        self.k = dpi / 25.4
        self.W, self.H = round(W_MM * self.k), round(H_MM * self.k)
        self.im = self._paper()
        self.d = ImageDraw.Draw(self.im)

    def px(self, v):
        return int(round(v * self.k))

    def _paper(self):
        rng = np.random.default_rng(2026)
        w, h = self.W // 4, self.H // 4
        n = np.zeros((h, w), np.float32)
        for s, a in ((1, 0.6), (2, 0.3), (6, 0.1)):
            small = rng.random((h // s + 2, w // s + 2)).astype(np.float32)
            n += a * np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC))
        n = (n - n.mean()) / (n.std() + 1e-6)
        g = Image.fromarray(np.clip(128 + 2.2 * n, 0, 255).astype(np.uint8)).resize((self.W, self.H), Image.BICUBIC)
        g = np.asarray(g, np.float32) / 128.0
        base = np.empty((self.H, self.W, 3), np.uint8)
        for c in range(3):
            base[..., c] = np.clip(PAPER[c] * g, 0, 255).astype(np.uint8)
        return Image.fromarray(base)

    def font(self, spec, mm):
        sz = self.px(mm)
        if isinstance(spec, tuple):
            path = spec[0]
            idx = spec[1]
            wght = spec[2] if len(spec) > 2 else None
            f = ImageFont.truetype(path, sz, index=idx) if idx is not None else ImageFont.truetype(path, sz)
            if wght is not None:
                try:
                    f.set_variation_by_axes([wght])
                except Exception:
                    pass
            return f
        return ImageFont.truetype(spec, sz)

    def text(self, x, y, s, spec, mm, fill=INK, anchor="la", spacing=0.0):
        f = self.font(spec, mm)
        if not spacing:
            self.d.text((self.px(x), self.px(y)), s, font=f, fill=fill, anchor=anchor)
            return
        widths = [self.d.textlength(ch, font=f) for ch in s]
        total = sum(widths) + self.px(spacing) * (len(s) - 1)
        cx = self.px(x) - (total / 2 if anchor[0] == "m" else 0)
        for ch, w in zip(s, widths):
            self.d.text((cx, self.px(y)), ch, font=f, fill=fill, anchor="l" + anchor[1])
            cx += w + self.px(spacing)

    def vtext(self, x, y, s, spec, mm, step, fill=INK, optical=False, tight_flat=False):
        f = self.font(spec, mm)
        if tight_flat:
            # 竖排正文：按每个字形墨迹中心定位，并对「一」等扁平字适度收紧前后步距，避免视觉断层
            bboxes = [f.getbbox(ch) for ch in s]
            cur_cy = self.px(y) + self.px(mm) * 0.5
            for i, (ch, bb) in enumerate(zip(s, bboxes)):
                cx = self.px(x) - (bb[0] + bb[2]) / 2.0
                cy = cur_cy - (bb[1] + bb[3]) / 2.0
                self.d.text((cx, cy), ch, font=f, fill=fill)
                if i + 1 < len(s):
                    nxt = s[i + 1]
                    factor = 0.76 if (ch in "一二" or nxt in "一二") else 1.0
                    cur_cy += self.px(step * factor)
            return
        if not optical:
            for i, ch in enumerate(s):
                self.d.text((self.px(x), self.px(y + i * step)), ch, font=f, fill=fill, anchor="mt")
            return
        # 按字形实际墨迹外框居中排布，消除楷体不同字形上下留白差异（如「心」与「境」）
        bboxes = [f.getbbox(ch) for ch in s]
        heights = [(bb[3] - bb[1]) for bb in bboxes]
        step_px = self.px(step)
        # 50% 等中心距 + 50% 等净间距，兼顾节奏感与视觉均匀
        total_span = step_px * (len(s) - 1) + heights[0] * 0.5 + heights[-1] * 0.5
        gap = (total_span - sum(heights)) / max(1, len(s) - 1)
        cur_top = self.px(y)
        for ch, bb, h in zip(s, bboxes, heights):
            cx = self.px(x) - (bb[0] + bb[2]) / 2.0
            cy = cur_top - bb[1]
            self.d.text((cx, cy), ch, font=f, fill=fill)
            cur_top += h + gap

    def para(self, x, y, w, s, spec, mm, lh, fill=INK2):
        f = self.font(spec, mm)
        lines, cur = [], ""
        for ch in s:
            if self.d.textlength(cur + ch, font=f) > self.px(w) and cur:
                if ch in "，。、；：」』）！？—·":
                    cur += ch
                    continue
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
        for i, ln in enumerate(lines):
            self.d.text((self.px(x), self.px(y + i * lh)), ln, font=f, fill=fill)
        return y + len(lines) * lh

    def rule(self, x0, y, x1, color=LINE, mm=0.7):
        self.d.line([(self.px(x0), self.px(y)), (self.px(x1), self.px(y))], fill=color, width=max(1, self.px(mm)))

    def vrule(self, x, y0, y1, color=LINE, mm=0.7):
        self.d.line([(self.px(x), self.px(y0)), (self.px(x), self.px(y1))], fill=color, width=max(1, self.px(mm)))

    def section_head(self, x, y, title, mm=28):
        self.d.rectangle([self.px(x), self.px(y + 4), self.px(x + 5.5), self.px(y + mm + 1)], fill=RED)
        self.text(x + 18, y, title, SERIF_B, mm, fill=INK)

    def multiply(self, layer, x, y):
        h, w = layer.shape[:2]
        X, Y = self.px(x), self.px(y)
        region = np.asarray(self.im.crop((X, Y, X + w, Y + h)), np.float32)
        region *= layer
        self.im.paste(Image.fromarray(np.clip(region, 0, 255).astype(np.uint8)), (X, Y))

    def paste_seamless_cutout(self, img_path, x_mm, y_mm, target_w_mm):
        raw = Image.open(img_path).convert("RGB")
        rw, rh = raw.size
        raw = raw.crop((int(rw * 0.02), int(rh * 0.02), int(rw * 0.98), int(rh * 0.96)))
        tw = self.px(target_w_mm)
        th = int(round(raw.height * tw / raw.width))
        resized = raw.resize((tw, th), Image.Resampling.LANCZOS)
        arr = np.asarray(resized, np.float32)

        m = max(12, tw // 40)
        corners = np.concatenate([
            arr[:m, :m].reshape(-1, 3),
            arr[:m, -m:].reshape(-1, 3),
            arr[-m:, :m].reshape(-1, 3),
            arr[-m:, -m:].reshape(-1, 3),
        ], axis=0)
        bg_med = np.median(corners, axis=0)
        paper_arr = np.array(PAPER, dtype=np.float32)
        dist = np.linalg.norm(arr - bg_med[None, None, :], axis=2)
        bg_weight = np.clip(1.0 - dist / 45.0, 0.0, 1.0)[..., None]
        arr = arr + bg_weight * (paper_arr[None, None, :] - bg_med[None, None, :])
        arr = np.clip(arr, 0, 255)

        fy = np.ones((th, 1), np.float32)
        fx = np.ones((1, tw), np.float32)
        pad_y = max(16, int(th * 0.07))
        pad_x = max(16, int(tw * 0.05))
        fy[:pad_y, 0] = np.linspace(0.0, 1.0, pad_y)
        fy[-pad_y:, 0] = np.linspace(1.0, 0.0, pad_y)
        fx[0, :pad_x] = np.linspace(0.0, 1.0, pad_x)
        fx[0, -pad_x:] = np.linspace(1.0, 0.0, pad_x)
        alpha = np.clip(fy * fx * 255.0, 0, 255).astype(np.uint8)

        rgba = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
        rgba.putalpha(Image.fromarray(alpha, "L"))
        self.im.paste(rgba, (self.px(x_mm), self.px(y_mm)), rgba)
        return th / self.k

    def paste_shadow(self, img, x, y, angle=0.0, blur_mm=4.0, off_mm=(3.0, 5.0), alpha=0.28):
        img = img.convert("RGBA")
        if angle:
            img = img.rotate(angle, resample=Image.BICUBIC, expand=True)
        a = img.split()[3]
        sh = Image.new("RGBA", img.size, (60, 45, 30, 0))
        sh.putalpha(a.point(lambda v: int(v * alpha)))
        pad = self.px(blur_mm * 3)
        shc = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
        shc.paste(sh, (pad, pad))
        shc = shc.filter(ImageFilter.GaussianBlur(self.px(blur_mm)))
        X, Y = self.px(x), self.px(y)
        self.im.paste(shc, (X - pad + self.px(off_mm[0]), Y - pad + self.px(off_mm[1])), shc)
        self.im.paste(img, (X, Y), img)
        return img.size


# ---------------------------------------------------------------- 画面素材渲染
def render_ink(pick, px_per_mm, crop_mm):
    old = painter.PX
    painter.PX = px_per_mm
    try:
        cv = LY.canvas(pick["seed"] + 1, guides=False)
        base = cv.img.copy()
        for st in compose(pick["sky"], pick["plant"], pick["creature"], pick["ground"], pick["seed"]):
            cv.paint(st)
        ink = np.clip(cv.img / np.maximum(base, 1e-4), 0, 1)
    finally:
        painter.PX = old
    x0, y0, x1, y1 = (int(round(v * px_per_mm)) for v in crop_mm)
    return ink[y0:y1, x0:x1]


def bookmark_object(pick, px_per_mm, seal=None):
    old = painter.PX
    painter.PX = px_per_mm
    try:
        cv = LY.canvas(pick["seed"] + 1, guides=False)
        for st in compose(pick["sky"], pick["plant"], pick["creature"], pick["ground"], pick["seed"]):
            cv.paint(st)
        if seal:
            from elements import SEAL
            cv.seal(SEAL[0], SEAL[1], SEAL[2], seal, font_path=KAI)
        core = Image.fromarray(np.clip(cv.img * 255, 0, 255).astype(np.uint8))
    finally:
        painter.PX = old
    b = int(round(4.0 * px_per_mm))
    im = Image.new("RGB", (core.width + 2 * b, core.height + 2 * b), (206, 172, 124))
    im.paste(core, (b, b))
    d = ImageDraw.Draw(im)
    hx, hy, hr = b + core.width // 2, b + int(6.5 * px_per_mm), int(1.8 * px_per_mm)
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=(120, 100, 80))
    d.rectangle([0, 0, im.width - 1, im.height - 1], outline=(176, 142, 98), width=max(1, int(0.3 * px_per_mm)))
    return im


def note_card_image():
    from note_card import render_note_card
    from note_prompt import CLOSING
    return render_note_card(theme=SAMPLE_THEME, note=SAMPLE_NOTE, closing=CLOSING, simplified=True)


def seal_image(name="开卷"):
    return Image.open(ROOT / "mi_printer" / "seals" / f"{name}.png").convert("RGBA")


# ---------------------------------------------------------------- 全版排版（简中 + 紧凑主视觉 + 底部 DDC2026 Logo）
def build(dpi):
    P = Poster(dpi)
    k = P.k

    # 宣纸细双线内框（35..1815 mm，底留 185 mm > 150 mm 易拉宝卷轴安全区）
    for inset, mm in ((30, 1.0), (36, 0.4)):
        P.d.rectangle(
            [P.px(inset), P.px(35 + inset - 30), P.px(W_MM - inset), P.px(1815 - inset + 30)],
            outline=LINE,
            width=max(1, P.px(mm)),
        )

    # 1. 顶部一行
    P.text(W_MM / 2, 74, HEADER, SERIF, 19.2, fill=INK2, anchor="mm", spacing=0.8)
    P.rule(150, 97, 650)

    # 2. 主视觉：水墨书签与竖排标题/导语向中心收拢聚气，消除中间空洞
    crop = (2.0, 11.0, 52.5, 160.0)
    art_y, art_h = 109.0, 396.0
    scale = art_h / (crop[3] - crop[1])
    art_x = 186.0
    ink = render_ink(HERO, k * scale, crop)
    P.multiply(ink, art_x, art_y)
    art_right = art_x + (crop[2] - crop[0]) * scale

    tx, ty, tc, ts = 602, 134, 84, 92
    P.vtext(tx, ty, TITLE, KAI, tc, ts, fill=INK, optical=True)
    # 「开卷」印章置于水墨画左侧留白处（贴近画作但不压画，整体与画作向版心靠拢）
    seal = seal_image("开卷")
    sw = P.px(32)
    seal = seal.resize((sw, int(seal.height * sw / seal.width)), Image.LANCZOS)
    P.im.paste(seal, (P.px(156) - sw // 2, P.px(390)), seal)
    for i, line in enumerate(LEAD):
        P.vtext(tx - 92 - i * 42, ty + 18 + i * 15, line, SERIF, 20.2, 26.5, fill=INK2, tight_flat=True)
    assert art_right < tx - 92 - 2 * 42 - 14, "主视觉压到竖排导语"

    # 3. 核心立意：当实体水墨作画，成为沟通的「第三载体」
    y = art_y + art_h + 16
    P.section_head(60, y, SEC1_TITLE, mm=26.5)
    y = P.para(60, y + 37, 680, SEC1_BODY, SERIF, 17.5, 26.8, fill=INK2) + 10

    # 4. 黄金平视区：端侧具身真机平台（无缝实物抠图） × 光量子混合算力
    P.rule(60, y, 740)
    y += 12
    P.section_head(60, y, SEC2_TITLE, mm=25.5)
    y += 35

    hw_path = HERE / "hardware_cutout.jpg"
    if hw_path.exists():
        hw_h = P.paste_seamless_cutout(hw_path, 72, y, 656)
        y += hw_h + 4
        P.text(W_MM / 2, y, HW_CAPTION, SANS, 11.8, fill=INK3, anchor="ma")
        y += 23

    # 四项技术支柱
    col_x = (64, 412)
    col_w = 324
    row_top = y
    for row_idx in range(2):
        row_end = row_top
        for col_idx in range(2):
            title, desc, accent = TECH_PILLARS[row_idx * 2 + col_idx]
            x = col_x[col_idx]
            P.vrule(x, row_top + 3, row_top + 20, color=accent, mm=2.2)
            P.text(x + 11, row_top, title, SERIF_B, 18.2, fill=INK)
            end_y = P.para(x + 11, row_top + 24, col_w - 12, desc, SERIF, 14.8, 21.5, fill=INK2)
            row_end = max(row_end, end_y)
        row_top = row_end + 7

    y = row_top + 3
    P.rule(60, y, 740, color=LINE, mm=0.5)
    my = y + 7
    seg_w = 680.0 / len(METRICS)
    for i, (val, lbl) in enumerate(METRICS):
        mx = 60 + seg_w * (i + 0.5)
        val_color = RED if i in (0, 1) else INK
        P.text(mx, my + 2, val, SERIF_B, 24.5, fill=val_color, anchor="ma")
        P.text(mx, my + 33, lbl, SANS, 13.2, fill=INK3, anchor="ma")
        if i > 0:
            P.vrule(60 + seg_w * i, my + 6, my + 45, color=LINE, mm=0.5)
    y = my + 54

    # 5. 现场三步体验
    P.rule(60, y, 740)
    y += 13
    P.section_head(60, y, SEC3_TITLE, mm=24.5)
    y += 45
    step_w = 216
    step_xs = (60, 292, 524)
    step_bottom = y
    for (num, head, body), sx in zip(STEPS_3COL, step_xs):
        cx, cy, r = sx + 14, y + 12, 14
        P.d.ellipse([P.px(cx - r), P.px(cy - r), P.px(cx + r), P.px(cy + r)], outline=RED, width=P.px(1.5))
        P.text(cx, cy + 1, num, KAI, 17.5, fill=RED, anchor="mm")
        P.text(sx + 35, y + 1, head, SERIF_B, 18.2, fill=INK)
        sy = P.para(sx, y + 29, step_w, body, SERIF, 14.8, 21.5, fill=INK2)
        step_bottom = max(step_bottom, sy)
    y = step_bottom + 12

    # 6. 底部双信物区（左右内容均在 [band_top, band_bot] 内垂直居中）
    P.rule(60, y, 740)
    band_top, band_bot = y, 1732
    bm = bookmark_object(SAMPLE, k, seal="安")
    card = note_card_image()
    card_w = P.px(118)
    card = card.resize((card_w, int(card.height * card_w / card.width)), Image.LANCZOS)
    bm_rot = bm.convert("RGBA").rotate(4, resample=Image.BICUBIC, expand=True)
    card_rot = card.convert("RGBA").rotate(-4, resample=Image.BICUBIC, expand=True)
    vis_h = max(bm_rot.height + P.px(1), card_rot.height + P.px(5)) / k
    y0 = (band_top + band_bot - vis_h) / 2.0
    P.paste_shadow(card, 138, y0 + 5, angle=-4)
    bw, bh = P.paste_shadow(bm, 62, y0 + 1, angle=4)

    # 先测算右侧文字块总高度，再垂直居中绘制
    rx = 322
    def _measure_para(w_mm, s, spec, mm, lh):
        f = P.font(spec, mm)
        lines, cur = [], ""
        for ch in s:
            if P.d.textlength(cur + ch, font=f) > P.px(w_mm) and cur:
                if ch in "，。、；：」』）！？—·":
                    cur += ch
                    continue
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
        return len(lines) * lh

    text_h = 0.0
    for kt, kd in KEEPSAKES:
        text_h += 28 + _measure_para(404, kd, SERIF, 15.2, 22.5) + 9
    text_h += 11 + _measure_para(412, SCENES, SANS, 13.0, 19.0) - 4
    ry = (band_top + band_bot - text_h) / 2.0

    for idx, (kt, kd) in enumerate(KEEPSAKES):
        P.vrule(rx, ry + 3, ry + 22, color=RED if idx == 0 else TEAL, mm=2.4)
        P.text(rx + 13, ry, kt, KAI, 23.5, fill=INK)
        ry = P.para(rx + 13, ry + 28, 404, kd, SERIF, 15.2, 22.5, fill=INK2) + 9
    P.rule(rx, ry + 2, 738, color=LINE, mm=0.5)
    ry_end = P.para(rx, ry + 11, 412, SCENES, SANS, 13.0, 19.0, fill=INK3)

    bottom = max(y0 + vis_h, ry_end)
    assert bottom < band_bot - 4, f"信物区挤压到底部 Logo：{bottom:.0f} mm"

    # 7. 底部官方 Logo + 团队落款栏（1734..1796 mm，底留 > 20 cm 卷轴安全区）
    P.rule(60, 1732, 740, color=LINE, mm=0.5)
    logo_path = HERE / "ddc2026_logo.png"
    if logo_path.exists():
        logo = Image.open(logo_path).convert("RGBA")
        lw = P.px(180)
        lh = int(round(logo.height * lw / logo.width))
        logo = logo.resize((lw, lh), Image.Resampling.LANCZOS)
        ly = P.px(1772) - lh // 2
        P.im.paste(logo, (P.px(60), ly), logo)
    P.text(740, 1760, FOOTER_L1, SERIF_B, 17.2, fill=INK, anchor="rm")
    P.text(740, 1786, FOOTER_L2, SANS, 13.2, fill=INK3, anchor="rm")
    return P, art_right


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dpi", type=int, default=150)
    args = ap.parse_args()
    P, _ = build(args.dpi)
    prev = P.im.resize((800, 2000), Image.LANCZOS)
    prev.save(HERE / "心境书签_易拉宝_预览.jpg", quality=92)
    stem = HERE / "心境书签_易拉宝_80x200cm_简中真机版"
    P.im.save(stem.with_suffix(".png"), dpi=(args.dpi, args.dpi), optimize=False)
    P.im.save(stem.with_suffix(".pdf"), resolution=args.dpi, quality=95)
    print(f"{P.W} x {P.H} px @ {args.dpi} dpi -> {stem}.png / .pdf")


if __name__ == "__main__":
    main()
