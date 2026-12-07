"""心境书签 · 展台全部 12 枚印章图鉴（A5 双页，148 x 210 mm，300 dpi 打印版，简体中文）。

全部 12 枚印章同等权重、不区分品类，每页 A5 均分展示 6 枚，全部采用实刻透明印面原图，
与 80 x 200 cm 易拉宝保持完全一致的东方美术馆宣纸视觉体系。

输出（bookmark_v2/poster/）：
  心境书签_12枚印章图鉴_A5双页.pdf     2 页 A5 打印版（148 x 210 mm，支持 A5 单面/双面打印）
  心境书签_12枚印章图鉴_A4横向拼版.pdf 1 页 A4 横向拼版（297 x 210 mm，左右各一页 A5，一刀裁开即用）
  心境书签_印章图鉴_A5_P1_预览.jpg     第 1 页预览图
  心境书签_印章图鉴_A5_P2_预览.jpg     第 2 页预览图
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SEALS_DIR = ROOT / "mi_printer" / "seals"

W_MM, H_MM = 148.0, 210.0
PAPER = (243, 237, 223)
INK = (36, 28, 22)
INK2 = (86, 72, 58)
INK3 = (138, 122, 102)
RED = (172, 42, 32)
LINE = (196, 176, 138)


def _pick_font(candidates):
    for item in candidates:
        path = item[0] if isinstance(item, tuple) else item
        if Path(path).exists():
            return item
    raise FileNotFoundError(f"No font found among: {candidates}")


KAI = _pick_font([
    "C:/Windows/Fonts/STKAITI.TTF",
    "C:/Windows/Fonts/simkai.ttf",
])
SERIF = _pick_font([
    ("C:/Windows/Fonts/NotoSerifSC-VF.ttf", None, 400),
    "C:/Windows/Fonts/STSONG.TTF",
])
SERIF_B = _pick_font([
    ("C:/Windows/Fonts/NotoSerifSC-VF.ttf", None, 700),
    "C:/Windows/Fonts/STSONG.TTF",
])
SANS = _pick_font([
    ("C:/Windows/Fonts/NotoSansSC-VF.ttf", None, 400),
    "C:/Windows/Fonts/msyh.ttc",
])

# 全部 12 枚实体印章同等定位（第 1 页前 6 枚，第 2 页后 6 枚）
ALL_SEALS = [
    ("青云直上", "愿你走向心里想去的高处", "给不肯将就、愿意选难走的路的人"),
    ("开卷", "愿你在字里行间遇见自己", "给爱想、爱把心事写下来的人"),
    ("厚德载物", "愿你接住别人时也被好好接住", "给总先替别人着想、把责任扛在肩上的人"),
    ("藏巧于拙", "愿你的安静也被看见", "给习惯把心事和本事都收得很深的人"),
    ("随缘", "愿你松手的时候一身轻", "给懂得允许自己停下、顺其自然的人"),
    ("喜乐", "愿你的笑也照亮自己", "给渴望与人靠近、总把温暖带给别人的人"),
    ("如愿", "愿心里那个愿望慢慢靠近", "给还在等待、仍然相信的人"),
    ("学无止境", "愿你永远保有好奇与热忱", "给始终在路上的探索者与终身学习者"),
    ("福", "愿日常细微处皆有安稳福气", "传统吉印，百搭每一张书签与诗笺"),
    ("财", "愿你的每一份耕耘皆有丰厚回响", "给踏实前行、盼望顺遂丰盈的人"),
    ("寿", "愿岁月绵长，身心常安", "赠自己，或送给珍重的长辈与亲友"),
    ("福猫", "愿一份松弛与好运常伴左右", "展台人气萌印，给需要轻松治愈的人"),
]


class CardA5:
    def __init__(self, dpi=300, seed=202605):
        self.k = dpi / 25.4
        self.W, self.H = round(W_MM * self.k), round(H_MM * self.k)
        self.im = self._paper(seed)
        self.d = ImageDraw.Draw(self.im)

    def px(self, mm):
        return int(round(mm * self.k))

    def _paper(self, seed):
        rng = np.random.default_rng(seed)
        w, h = self.W // 3, self.H // 3
        n = np.zeros((h, w), np.float32)
        for s, a in ((1, 0.6), (2, 0.3), (6, 0.1)):
            small = rng.random((h // s + 2, w // s + 2)).astype(np.float32)
            n += a * np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC))
        n = (n - n.mean()) / (n.std() + 1e-6)
        g = Image.fromarray(np.clip(128 + 2.0 * n, 0, 255).astype(np.uint8)).resize((self.W, self.H), Image.BICUBIC)
        g = np.asarray(g, np.float32) / 128.0
        base = np.empty((self.H, self.W, 3), np.uint8)
        for c in range(3):
            base[..., c] = np.clip(PAPER[c] * g, 0, 255).astype(np.uint8)
        return Image.fromarray(base)

    def font(self, spec, mm):
        sz = max(8, self.px(mm))
        if isinstance(spec, tuple):
            path, idx = spec[0], spec[1]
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

    def rule(self, x0, y, x1, color=LINE, mm=0.28):
        self.d.line([(self.px(x0), self.px(y)), (self.px(x1), self.px(y))], fill=color, width=max(1, self.px(mm)))

    def draw_frame(self):
        for inset, w_mm in ((6.5, 0.35), (8.2, 0.16)):
            self.d.rectangle(
                [self.px(inset), self.px(inset), self.px(W_MM - inset), self.px(H_MM - inset)],
                outline=LINE,
                width=max(1, self.px(w_mm)),
            )


def build_page(items, page_num, total_pages=2, dpi=300):
    C = CardA5(dpi, seed=202604 + page_num)
    C.draw_frame()

    # 统一顶部标题区（两页完全同等定位）
    cn_num = "一" if page_num == 1 else "二"
    C.text(W_MM / 2, 14.5, f"心境书签 · 展台十二枚印章图鉴（{cn_num}）", SERIF, 3.3, fill=INK3, anchor="mm", spacing=0.35)
    C.text(W_MM / 2, 23.0, "择一朱砂 · 亲手落印", KAI, 7.6, fill=INK, anchor="mm", spacing=0.6)
    C.text(W_MM / 2, 30.2, "画作收笔后，可依诗笺推荐或随心所喜，亲手为书签盖章", SERIF, 2.95, fill=INK2, anchor="mm")
    C.rule(14, 34.5, W_MM - 14, color=LINE, mm=0.30)

    # 每页 6 枚均分（37.0 .. 184.0 mm，每行 24.5 mm，舒展大气）
    y_start = 37.2
    row_h = 24.5
    seal_cx = 25.0
    text_x = 40.5

    for idx, (name, wish, who) in enumerate(items):
        ry = y_start + idx * row_h
        cy = ry + row_h / 2.0

        seal_path = SEALS_DIR / f"{name}.png"
        if not seal_path.exists():
            raise FileNotFoundError(f"Missing seal image: {seal_path}")
        im = Image.open(seal_path).convert("RGBA")
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        scale = min(C.px(16.0) / im.width, C.px(17.5) / im.height)
        nw, nh = max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
        C.im.paste(im, (C.px(seal_cx) - nw // 2, C.px(cy) - nh // 2), im)

        # 右侧三行垂直居中排布
        C.d.rectangle([C.px(text_x), C.px(ry + 4.4), C.px(text_x + 1.15), C.px(ry + 9.5)], fill=RED)
        C.text(text_x + 3.2, ry + 6.9, name, KAI, 5.5, fill=INK, anchor="lm")
        C.text(text_x + 3.2, ry + 13.1, f"「{wish}」", SERIF_B, 3.35, fill=RED, anchor="lm")
        C.text(text_x + 3.2, ry + 18.7, who, SERIF, 3.05, fill=INK2, anchor="lm")

        if idx < len(items) - 1:
            C.rule(15, ry + row_h, W_MM - 15, color=(216, 202, 172), mm=0.18)

    # 统一页脚
    C.rule(14, 186.2, W_MM - 14, color=LINE, mm=0.30)
    tip = (
        "轻蘸印泥后先在草稿纸试印，垂直轻压 1–2 秒提起更清晰 · 盖完请归位"
        if page_num == 1
        else "全部 12 枚实体印章均陈列于展台印章盒中，可单印落款或双印成趣"
    )
    C.text(W_MM / 2, 191.2, tip, SANS, 2.7, fill=INK2, anchor="mm")
    C.text(
        W_MM / 2,
        196.8,
        f"DDC 2026 地瓜机器人黑客松 · Embodied+ 团队 · 心境书签   {page_num} / {total_pages}",
        SERIF,
        2.55,
        fill=INK3,
        anchor="mm",
        spacing=0.2,
    )
    return C


def build_a4_spread(p1: Image.Image, p2: Image.Image, dpi=300):
    """拼成一张 A4 横向（297 x 210 mm）方便普通 A4 打印机一页打出两张 A5 并沿中线裁切。"""
    k = dpi / 25.4
    W, H = round(297.0 * k), round(210.0 * k)
    canvas = Image.new("RGB", (W, H), PAPER)
    canvas.paste(p1, (0, 0))
    canvas.paste(p2, (W - p2.width, 0))
    d = ImageDraw.Draw(canvas)
    mx = W // 2
    d.line([(mx, 0), (mx, round(5.5 * k))], fill=LINE, width=max(1, round(0.2 * k)))
    d.line([(mx, H - round(5.5 * k)), (mx, H)], fill=LINE, width=max(1, round(0.2 * k)))
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dpi", type=int, default=300)
    args = ap.parse_args()

    c1 = build_page(ALL_SEALS[:6], 1, 2, args.dpi)
    c2 = build_page(ALL_SEALS[6:], 2, 2, args.dpi)

    pdf_a5 = HERE / "心境书签_12枚印章图鉴_A5双页.pdf"
    c1.im.save(pdf_a5, save_all=True, append_images=[c2.im], resolution=args.dpi, quality=95)

    a4 = build_a4_spread(c1.im, c2.im, args.dpi)
    pdf_a4 = HERE / "心境书签_12枚印章图鉴_A4横向拼版.pdf"
    a4.save(pdf_a4, resolution=args.dpi, quality=95)

    c1.im.save(HERE / "心境书签_印章图鉴_A5_P1.png", dpi=(args.dpi, args.dpi), optimize=False)
    c2.im.save(HERE / "心境书签_印章图鉴_A5_P2.png", dpi=(args.dpi, args.dpi), optimize=False)
    c1.im.resize((740, 1050), Image.Resampling.LANCZOS).save(HERE / "心境书签_印章图鉴_A5_P1_预览.jpg", quality=92)
    c2.im.resize((740, 1050), Image.Resampling.LANCZOS).save(HERE / "心境书签_印章图鉴_A5_P2_预览.jpg", quality=92)
    print(f"OK @ {args.dpi} dpi -> {pdf_a5.name} & {pdf_a4.name}")


if __name__ == "__main__":
    main()
