"""Pre-generate studio-quality static MP3 voice prompts for all 58 fixed lines in 心境书签."""
import asyncio
import ctypes
import json
import sys
from pathlib import Path

import edge_tts

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
STATIC_DIR = APP_DIR / "static"
AUDIO_DIR = STATIC_DIR / "audio"
sys.path.insert(0, str(ROOT_DIR))

import quiz_data  # noqa: E402

VOICE = "zh-CN-XiaoxiaoNeural"
RATE = "-6%"

kernel32 = ctypes.windll.kernel32
LCMAP_SIMPLIFIED_CHINESE = 0x02000000


def to_simp(text: str) -> str:
    if not text:
        return text
    n = len(text) + 4
    buf = ctypes.create_unicode_buffer(n)
    res = kernel32.LCMapStringEx("zh-CN", LCMAP_SIMPLIFIED_CHINESE, text, len(text), buf, n, None, None, 0)
    return buf.value[:res] if res > 0 else text


def collect_lines():
    lines = []
    seen = set()

    def add(raw):
        s = to_simp(raw).strip()
        if s and s not in seen:
            seen.add(s)
            lines.append(s)

    add(quiz_data.ENTRY["q"])
    for _theme, sets in quiz_data.SETS.items():
        for qs in sets:
            add(qs["intro"])
            for q in qs["questions"]:
                add(q["q"])
    add("谢谢你。机器人正在为你作画，也在为你写一张小便签。")
    return lines


async def synth_one(sem, idx, text, out_path):
    if out_path.exists() and out_path.stat().st_size > 1000:
        return
    clean = text.replace("「", "").replace("」", "")
    async with sem:
        for attempt in range(3):
            try:
                comm = edge_tts.Communicate(clean, VOICE, rate=RATE)
                await comm.save(str(out_path))
                if out_path.exists() and out_path.stat().st_size > 1000:
                    return
            except Exception as e:
                if attempt == 2:
                    raise RuntimeError(f"Failed v{idx:02d} ({text}): {e}")
                await asyncio.sleep(1.0)


async def main():
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    lines = collect_lines()
    print(f"Generating {len(lines)} static neural MP3 files with {VOICE}...")
    sem = asyncio.Semaphore(6)
    mapping = {}
    tasks = []
    for i, text in enumerate(lines):
        fn = f"v{i:02d}.mp3"
        mapping[text] = f"audio/{fn}"
        tasks.append(synth_one(sem, i, text, AUDIO_DIR / fn))
    await asyncio.gather(*tasks)

    js_path = STATIC_DIR / "audio_map.js"
    js_path.write_text(
        "/* Pre-generated static neural voice prompts */\n"
        '"use strict";\n'
        f"window.AUDIO_MAP = {json.dumps(mapping, ensure_ascii=False, indent=2)};\n",
        encoding="utf-8",
    )
    total_kb = sum(p.stat().st_size for p in AUDIO_DIR.glob("*.mp3")) / 1024
    print(f"DONE! {len(lines)} MP3s ({total_kb:.1f} KB total) -> {js_path}")


if __name__ == "__main__":
    asyncio.run(main())
