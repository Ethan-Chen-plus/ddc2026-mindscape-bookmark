"""Render the '心境书签' result note card (1040x1560 px) for Xiaomi Pocket Photo Printer.

Features:
- Simplified Chinese body text (主题、评语、竖排诗句、推荐理由、结语) in STKAITI (华文楷体)
- Real extracted red seal stamp images from `seals/<seal_name>.png` (preserving exact traditional
  carved artwork, scroll/gourd/square shapes, and zero white halo on warm xuan-paper!)
- Warm xuan-paper background (#fbf7ee) with subtle organic fiber grain & vignette + double inner border
- Intentionally OMITS the web-only pickup prompt (`便签已从打印机出来了，记得带走哦。`)
- Compatible with Ubuntu `server.py`'s `note` JSON schema (both Simplified & Traditional keys/seal names!)

SAFETY:
- By default ONLY renders a preview image.
- Printing requires passing `--confirm-print` explicitly (or `confirm=True` in code).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
from PIL import Image, ImageChops, ImageDraw, ImageFont

PRINT_W = 1040
PRINT_H = 1560

FONT_DIR = pathlib.Path(r"C:\Windows\Fonts")
SEALS_DIR = pathlib.Path(__file__).with_name("seals")
CLOSING_DEFAULT = "当然，根据自己的喜好来挑，也是很不错的选择哟！"

# Colors tuned for crisp ZINK printing (darker ink + cleaner warm paper to prevent bluish edge cast)
PAPER_CARD = (252, 249, 242)    # clean warm xuan-paper
INK = (18, 15, 13)              # deep ink black for sharp ZINK text
INK_3 = (86, 76, 64)            # darker muted gray-brown so closing line prints clearly
LINE_COL = (184, 165, 132)      # slightly richer warm gold-tan border/divider
SEAL_RED = (166, 36, 28)        # rich vermilion red for theme header
SEAL_INK = (251, 240, 226)      # #fbf0e2

# Map both Traditional and Simplified seal names -> canonical PNG filename in `seals/`
SEAL_ALIAS = {
    "厚德载物": "厚德载物",
    "厚德載物": "厚德载物",
    "藏巧于拙": "藏巧于拙",
    "藏巧於拙": "藏巧于拙",
    "开卷": "开卷",
    "開卷": "开卷",
    "如愿": "如愿",
    "如願": "如愿",
    "青云直上": "青云直上",
    "青雲直上": "青云直上",
    "随缘": "随缘",
    "隨緣": "随缘",
    "喜乐": "喜乐",
    "喜樂": "喜乐",
}

# Lightweight built-in Trad->Simp table for common characters in our themes/notes
_T2S_MAP = str.maketrans(
    "書籤評語詩體推薦蓋紙間長風過歸處觀心開卷厚德載物藏巧於拙隨緣喜樂如願青雲直上"
    "這張裡頭來得突然卻遞出去份學無止境財壽貓與給為溫柔還願總著別萬千點點選擇約喲"
    "讀燈樹葉鳥鶴雲陽陰雨雪簷傘輕彎舊門徑橋歲時節靜緩遠近聽見問答題謝認個幾對進"
    "讓帶寫實畫筆墨色顏換動聲音樂響開始結終從容獨一無二世界裡風景美好歡暢安寧",
    "书签评语诗体推荐盖纸间长风过归处观心开卷厚德载物藏巧于拙随缘喜乐如愿青云直上"
    "这张里头来得突然却递出去份学无止境财寿猫与给为温柔还愿总着别万千点点选择约哟"
    "读灯树叶鸟鹤云阳阴雨雪檐伞轻弯旧门径桥岁时节静缓远近听见问答题目认个几对进"
    "让带写实画笔墨色颜换动声音乐响开始结终从容独一无二世界里风景美好欢畅安宁"[:164],
) if False else {}


def _to_simplified(text: str) -> str:
    """Convert common Traditional characters to Simplified if opencc/zhconv isn't installed."""
    if not text:
        return text
    try:
        import zhconv  # type: ignore
        return zhconv.convert(text, "zh-cn")
    except Exception:
        pass
    pairs = (
        ("書", "书"), ("籤", "签"), ("評", "评"), ("語", "语"), ("詩", "诗"), ("體", "体"),
        ("推", "推"), ("薦", "荐"), ("蓋", "盖"), ("紙", "纸"), ("間", "间"), ("長", "长"),
        ("風", "风"), ("過", "过"), ("歸", "归"), ("處", "处"), ("觀", "观"), ("開", "开"),
        ("載", "载"), ("於", "于"), ("隨", "随"), ("緣", "缘"), ("樂", "乐"), ("願", "愿"),
        ("雲", "云"), ("這", "这"), ("張", "张"), ("裡", "里"), ("來", "来"), ("卻", "却"),
        ("遞", "递"), ("學", "学"), ("無", "无"), ("財", "财"), ("壽", "寿"), ("貓", "猫"),
        ("與", "与"), ("給", "给"), ("為", "为"), ("溫", "温"), ("還", "还"), ("總", "总"),
        ("著", "着"), ("別", "别"), ("萬", "万"), ("選", "选"), ("擇", "择"), ("讀", "读"),
        ("燈", "灯"), ("樹", "树"), ("葉", "叶"), ("鳥", "鸟"), ("鶴", "鹤"), ("陽", "阳"),
        ("陰", "阴"), ("簷", "檐"), ("傘", "伞"), ("輕", "轻"), ("彎", "弯"), ("舊", "旧"),
        ("門", "门"), ("徑", "径"), ("橋", "桥"), ("歲", "岁"), ("時", "时"), ("節", "节"),
        ("靜", "静"), ("緩", "缓"), ("遠", "远"), ("聽", "听"), ("見", "见"), ("問", "问"),
        ("題", "题"), ("謝", "谢"), ("認", "认"), ("個", "个"), ("幾", "几"), ("對", "对"),
        ("進", "进"), ("讓", "让"), ("帶", "带"), ("寫", "写"), ("實", "实"), ("畫", "画"),
        ("筆", "笔"), ("顏", "颜"), ("換", "换"), ("動", "动"), ("聲", "声"), ("響", "响"),
        ("結", "结"), ("終", "终"), ("從", "从"), ("獨", "独"), ("風", "风"), ("歡", "欢"),
        ("暢", "畅"), ("寧", "宁"), ("紅", "红"), ("錯", "错"), ("當", "当"), ("覺", "觉"),
        ("嗎", "吗"), ("會", "会"), ("樣", "样"), ("這", "这"), ("條", "条"), ("隻", "只"),
        ("點", "点"), ("線", "线"), ("飛", "飞"), ("夢", "梦"), ("氣", "气"), ("開", "开"),
        ("關", "关"), ("頭", "头"), ("邊", "边"), ("後", "后"), ("發", "发"), ("變", "变"),
        ("現", "现"), ("經", "经"), ("歷", "历"), ("留", "留"), ("憶", "忆"), ("愛", "爱"),
        ("親", "亲"), ("熱", "热"), ("鬧", "闹"), ("寬", "宽"), ("擔", "担"), ("張", "张"),
        ("揚", "扬"), ("灑", "洒"), ("脫", "脱"), ("強", "强"), ("夠", "够"), ("滿", "满"),
        ("銀", "银"), ("藍", "蓝"), ("綠", "绿"), ("黃", "黄"), ("烏", "乌"), ("賊", "贼"),
        ("機", "机"), ("器", "器"), ("裝", "装"), ("飾", "饰"), ("圖", "图"), ("場", "场"),
        ("應", "应"), ("該", "该"), ("許", "许"), ("訴", "诉"), ("說", "说"), ("話", "话"),
        ("請", "请"), ("誰", "谁"), ("記", "记"), ("錄", "录"), ("號", "号"), ("碼", "码"),
    )
    table = str.maketrans(dict(pairs))
    return text.translate(table)


def _pick_font(size: int) -> ImageFont.FreeTypeFont:
    # Cross-platform Simplified Chinese Kaiti lookup (Windows + Ubuntu)
    candidates = [
        pathlib.Path(__file__).with_name("fonts") / "STKAITI.TTF",
        FONT_DIR / "STKAITI.TTF",
        FONT_DIR / "simkai.ttf",
        FONT_DIR / "STSONG.TTF",
        FONT_DIR / "kaiu.ttf",
        pathlib.Path("/home/ubuntu/.local/share/fonts/ctex-win/STKAITI.TTF"),
        pathlib.Path("/home/ubuntu/.local/share/fonts/ctex-win/simkai.ttf"),
        pathlib.Path("/usr/share/fonts/truetype/arphic-gkai00mp/gkai00mp.ttf"),
        pathlib.Path("/usr/share/fonts/truetype/arphic-bkai00mp/bkai00mp.ttf"),
        FONT_DIR / "msyh.ttc",
    ]
    for p in candidates:
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def _make_xuan_paper(w: int = PRINT_W, h: int = PRINT_H, base=PAPER_CARD, seed: int = 2026) -> Image.Image:
    rng = random.Random(seed)
    gw, gh = w // 4, h // 4
    grain = Image.new("RGB", (gw, gh), base)
    px = grain.load()
    br, bg, bb = base
    for y in range(gh):
        for x in range(gw):
            # Clean subtle warm paper fiber without dark edge vignette (avoids ZINK blue cast on edges)
            d = rng.randint(-3, 3)
            px[x, y] = (
                max(0, min(255, br + d)),
                max(0, min(255, bg + d)),
                max(0, min(255, bb + d)),
            )
    return grain.resize((w, h), Image.Resampling.BILINEAR)


def _draw_dashed_line(draw: ImageDraw.ImageDraw, x0: int, y: int, x1: int, color, width: int = 2, dash: int = 14, gap: int = 10) -> None:
    x = x0
    while x < x1:
        draw.line([(x, y), (min(x + dash, x1), y)], fill=color, width=width)
        x += dash + gap


def _load_real_seal(name: str, max_w: int = 166, max_h: int = 210) -> Image.Image | None:
    canon = SEAL_ALIAS.get(name, _to_simplified(name))
    p = SEALS_DIR / f"{canon}.png"
    if not p.exists():
        return None
    im = Image.open(p).convert("RGBA")
    # Scale proportionally to fit nicely within (max_w, max_h) while keeping visual weight balanced
    w, h = im.size
    ratio = w / float(h)
    # Square seals (e.g. 厚德载物 20x20mm) look best around ~160x160;
    # Tall seals (15x35mm / 18x30mm) look best around ~195-210px tall!
    target_h = 160 if ratio > 0.8 else max_h
    scale = min(max_w / w, target_h / h)
    nw = max(1, int(round(w * scale)))
    nh = max(1, int(round(h * scale)))
    return im.resize((nw, nh), Image.Resampling.LANCZOS)


def _paste_seal_multiply(base_im: Image.Image, seal_rgba: Image.Image, x: int, y: int) -> None:
    """Blend real red seal onto xuan-paper with subtle multiply feel so paper grain shines through."""
    sw, sh = seal_rgba.size
    region = base_im.crop((x, y, x + sw, y + sh)).convert("RGB")
    seal_rgb = Image.new("RGB", (sw, sh), (255, 255, 255))
    seal_rgb.paste(seal_rgba.convert("RGB"), (0, 0), seal_rgba.getchannel("A"))
    multiplied = ImageChops.multiply(region, seal_rgb)
    # Blend 85% multiply + 15% normal alpha for rich vermilion vibrancy on ZINK paper
    normal = region.copy()
    normal.paste(seal_rgba.convert("RGB"), (0, 0), seal_rgba.getchannel("A"))
    blended = Image.blend(normal, multiplied, 0.82)
    base_im.paste(blended, (x, y))


def _draw_fallback_seal(base_im: Image.Image, x: int, y: int, name: str, size: int = 152) -> None:
    stamp = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(stamp)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=8, fill=(*SEAL_RED, 255))
    d.rounded_rectangle([7, 7, size - 8, size - 8], radius=4, outline=(*PAPER_CARD, 255), width=4)
    chars = list(name)
    cx = cy = size / 2.0
    if len(chars) <= 2:
        f = _pick_font(int(size * 0.36))
        for idx, ch in enumerate(chars):
            py = cy + (-size * 0.19 if idx == 0 else size * 0.19) if len(chars) == 2 else cy
            d.text((cx, py), ch, font=f, fill=(*SEAL_INK, 255), anchor="mm")
    else:
        f = _pick_font(int(size * 0.35))
        slots = [
            (cx + size * 0.19, cy - size * 0.19),
            (cx + size * 0.19, cy + size * 0.19),
            (cx - size * 0.19, cy - size * 0.19),
            (cx - size * 0.19, cy + size * 0.19),
        ]
        for ch, (px, py) in zip(chars[:4], slots):
            d.text((px, py), ch, font=f, fill=(*SEAL_INK, 255), anchor="mm")
    base_im.paste(stamp, (x, y), stamp)


def _measure_spaced(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, spacing: int = 0) -> float:
    if not text:
        return 0.0
    total = 0.0
    for i, ch in enumerate(text):
        total += draw.textlength(ch, font=font)
        if i < len(text) - 1:
            if not (ch == "—" and text[i + 1] == "—"):
                total += spacing
    return total


def _wrap_cjk_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int, letter_spacing: int = 0) -> list[str]:
    no_line_start = set("，。、；：！？）」』》】—…")
    lines: list[str] = []
    cur = ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        test = cur + ch
        tw = _measure_spaced(draw, test, font, letter_spacing)
        if tw <= max_w or not cur:
            cur = test
        else:
            if ch in no_line_start:
                if tw <= max_w + font.size * 0.65:
                    cur = test
                    continue
                elif len(cur) > 1:
                    lines.append(cur[:-1])
                    cur = cur[-1] + ch
                    continue
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def _draw_spaced_line(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill,
    spacing: int = 0,
    justify_width: float | None = None,
    stroke_width: int = 0,
) -> None:
    if not text:
        return
    if justify_width is not None and len(text) > 1:
        raw_w = sum(draw.textlength(ch, font=font) for ch in text)
        extra = justify_width - raw_w
        step_gap = extra / (len(text) - 1) if 0 < extra < font.size * 3.0 else float(spacing)
    else:
        step_gap = float(spacing)

    cx = float(x)
    for i, ch in enumerate(text):
        draw.text((cx, y), ch, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=fill)
        gap = 0.0 if (i < len(text) - 1 and ch == "—" and text[i + 1] == "—") else step_gap
        cx += draw.textlength(ch, font=font) + gap


def render_note_card(
    theme: str,
    note: dict,
    closing: str = CLOSING_DEFAULT,
    simplified: bool = True,
    out_path: str | pathlib.Path | None = None,
) -> Image.Image:
    """Render the 1040x1560 px result note card in Simplified Chinese + real carved seal image."""
    conv = _to_simplified if simplified else (lambda s: s)

    theme_s = conv(theme)
    review_text = conv(note.get("评语") or note.get("評語") or "")
    poem_raw = note.get("诗") or note.get("詩") or []
    poem_lines = [conv(l) for l in poem_raw if l.strip()]
    seal_name_raw = note.get("印章", "开卷")
    seal_name_s = conv(seal_name_raw)
    rec_reason = conv(note.get("推荐理由") or note.get("推薦理由") or "")
    closing_s = conv(closing) if closing else ""

    im = _make_xuan_paper(PRINT_W, PRINT_H)
    draw = ImageDraw.Draw(im)

    # Safe margins (~68px) so ZINK's slight edge crop never clips the border
    m_outer = 68
    m_inner = 82
    draw.rectangle([m_outer, m_outer, PRINT_W - m_outer, PRINT_H - m_outer], outline=LINE_COL, width=3)
    draw.rectangle([m_inner, m_inner, PRINT_W - m_inner, PRINT_H - m_inner], outline=(218, 203, 174), width=1)

    pad_x = 136
    content_w = PRINT_W - 2 * pad_x

    # 1. Theme tag: `【相逢】`
    theme_font = _pick_font(48)
    y = 144
    _draw_spaced_line(draw, pad_x - 10, y, f"【{theme_s}】", theme_font, SEAL_RED, spacing=12, stroke_width=1)
    y += 96

    # 2. Evaluation paragraph (`评语`, Simplified Chinese — darkened with crisp 1px stroke for ZINK contrast)
    review_size = 44 if len(review_text) <= 58 else 40
    review_font = _pick_font(review_size)
    review_lines = _wrap_cjk_lines(draw, review_text, review_font, content_w, letter_spacing=2)
    review_step = int(review_size * 1.72)

    for idx, line in enumerate(review_lines):
        is_last = idx == len(review_lines) - 1
        _draw_spaced_line(
            draw,
            pad_x,
            y,
            line,
            review_font,
            INK,
            spacing=2,
            justify_width=None if is_last else float(content_w),
            stroke_width=1,
        )
        y += review_step

    # 3. Bottom Seal Section (using real extracted red seal PNG!)
    seal_im = _load_real_seal(seal_name_raw, max_w=166, max_h=215)
    seal_box_w = 168  # consistent visual slot width on the left so text aligns cleanly across all 7 seals
    seal_h = seal_im.height if seal_im is not None else 152

    rec_text = f"推荐你盖上「{seal_name_s}」——{rec_reason}。"
    rec_font = _pick_font(37)
    close_font = _pick_font(31)

    seal_gap = 34
    seal_text_x = pad_x + seal_box_w + seal_gap
    seal_text_w = (PRINT_W - pad_x) - seal_text_x

    rec_lines = _wrap_cjk_lines(draw, rec_text, rec_font, seal_text_w, letter_spacing=1)
    close_lines = _wrap_cjk_lines(draw, closing_s, close_font, seal_text_w, letter_spacing=1) if closing_s else []

    rec_step = int(37 * 1.58)
    close_step = int(31 * 1.55)
    text_block_h = len(rec_lines) * rec_step + (14 if close_lines else 0) + len(close_lines) * close_step
    seal_block_h = max(seal_h, text_block_h)

    bottom_safe = PRINT_H - 138
    seal_block_top = bottom_safe - seal_block_h
    divider_y = seal_block_top - 38

    _draw_dashed_line(draw, pad_x, divider_y, PRINT_W - pad_x, LINE_COL, width=2, dash=14, gap=10)

    # Paste real seal centered in left slot
    if seal_im is not None:
        sx = pad_x + (seal_box_w - seal_im.width) // 2
        sy = seal_block_top + (seal_block_h - seal_im.height) // 2
        _paste_seal_multiply(im, seal_im, sx, sy)
        draw = ImageDraw.Draw(im)
    else:
        _draw_fallback_seal(im, pad_x + (seal_box_w - 152) // 2, seal_block_top + (seal_block_h - 152) // 2, seal_name_raw)
        draw = ImageDraw.Draw(im)

    # Recommendation + closing text vertically centered alongside seal
    ty = seal_block_top + (seal_block_h - text_block_h) // 2
    for line in rec_lines:
        _draw_spaced_line(draw, seal_text_x, ty, line, rec_font, INK, spacing=1, stroke_width=1)
        ty += rec_step
    if close_lines:
        ty += 14
        for line in close_lines:
            _draw_spaced_line(draw, seal_text_x, ty, line, close_font, INK_3, spacing=1, stroke_width=0)
            ty += close_step

    # 4. Vertical Poem (right-to-left two columns centered cleanly between review & divider)
    if poem_lines:
        avail_top = y + 24
        avail_bot = divider_y - 34
        avail_h = max(200, avail_bot - avail_top)

        max_chars = max(len(l) for l in poem_lines)
        poem_size = max(46, min(64, int(avail_h / (max_chars * 1.24))))
        poem_font = _pick_font(poem_size)
        char_step = int(poem_size * 1.24)
        col_h = max_chars * char_step
        poem_start_y = avail_top + max(0, (avail_h - col_h) // 2)

        col_gap = 122 if len(poem_lines) == 2 else 104
        total_w = col_gap * (len(poem_lines) - 1)
        right_cx = PRINT_W / 2.0 + total_w / 2.0

        for ci, pline in enumerate(poem_lines):
            cx = right_cx - ci * col_gap
            cy = poem_start_y + poem_size / 2.0
            for ch in pline:
                draw.text((cx, cy), ch, font=poem_font, fill=INK, anchor="mm", stroke_width=1, stroke_fill=INK)
                cy += char_step

    # NOTE: Web-only pickup line (`便签已从打印机出来了，记得带走哦。`) is intentionally omitted!

    if out_path is not None:
        out = pathlib.Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        im.save(out)
    return im


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Simplified Chinese '心境书签' note card with real seal PNG")
    parser.add_argument("--json", type=pathlib.Path, help="Path to a session note JSON")
    parser.add_argument("--theme", default="相逢")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("preview_note_card.png"))
    parser.add_argument("--confirm-print", action="store_true", help="Required safety flag to actually print")
    args = parser.parse_args()

    if args.json:
        data = json.loads(args.json.read_text(encoding="utf-8"))
        theme = data.get("theme", args.theme)
        note = data.get("note", data)
        closing = data.get("closing", CLOSING_DEFAULT)
    else:
        theme = args.theme
        note = {
            "评语": "雨来得突然，你却先把伞递了出去。那份不假思索的好意，像雨后那枝更红的梅。愿你被这世界温柔接住，也一直这样暖着别人。",
            "诗体": "七言",
            "诗": ["一伞轻分檐下雨", "半天晴照雨中梅"],
            "印章": "厚德载物",
            "推荐理由": "你的好意，总是先想着别人",
        }
        closing = CLOSING_DEFAULT

    render_note_card(theme=theme, note=note, closing=closing, out_path=args.out)
    print(f"Preview saved: {args.out.resolve()} ({PRINT_W}x{PRINT_H})")

    if args.confirm_print:
        from xiaomi_printer import MiPocketPrinter, load_config

        cfg = load_config()
        with MiPocketPrinter(cfg["address"], cfg["token"]) as p:
            jid = p.print_image(
                args.out,
                fit="contain",
                confirm=True,
                on_progress=lambda c, t: print(f"\rUploading {c}/{t}", end="", flush=True),
                on_status=lambda s: print("\nStatus:", s),
            )
            print(f"\nPrinted job_id={jid}")


if __name__ == "__main__":
    main()
