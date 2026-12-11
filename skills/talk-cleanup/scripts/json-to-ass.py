#!/usr/bin/env python3
"""Convert Whisper word-timestamp JSON into styled ASS subtitles with word highlight."""

import argparse
import json
from pathlib import Path


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    cs = int(round(sec * 100))
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, c = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def esc_ass(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def extract_words(data: dict) -> list[dict]:
    words = []
    for seg in data.get("segments", []):
        for w in seg.get("words", []):
            txt = (w.get("word") or "").strip()
            if txt and "start" in w and "end" in w:
                words.append({"word": txt, "start": float(w["start"]), "end": float(w["end"])})
    return words


def chunk_words(words: list[dict], max_words: int = 5, max_gap: float = 0.8) -> list[list[dict]]:
    chunks, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or (w["start"] - cur[-1]["end"]) > max_gap):
            chunks.append(cur)
            cur = []
        cur.append(w)
        if w["word"][-1:] in ".!?" and len(cur) >= 3:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input_json", type=Path)
    ap.add_argument("output_ass", type=Path)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--font-size", type=int, default=56)
    ap.add_argument("--margin-v", type=int, default=80)
    ap.add_argument("--max-words", type=int, default=5)
    args = ap.parse_args()

    data = json.loads(args.input_json.read_text(encoding="utf-8"))
    words = extract_words(data)
    chunks = chunk_words(words, max_words=args.max_words)

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {args.width}
PlayResY: {args.height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{args.font_size},&H00FFFFFF,&H0000D7FF,&H00181818,&H80000000,1,0,0,0,100,100,0,0,1,4,2,2,60,60,{args.margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    # Render per-word highlight events so active word pops in gold (#FFD700 -> &H0000D7FF BGR)
    events = []
    for chunk in chunks:
        for i, active in enumerate(chunk):
            ev_start = active["start"]
            ev_end = chunk[i + 1]["start"] if i + 1 < len(chunk) else active["end"]
            if ev_end <= ev_start:
                ev_end = ev_start + 0.05
            parts = []
            for j, w in enumerate(chunk):
                txt = esc_ass(w["word"])
                if j == i:
                    parts.append(r"{\c&H0000D7FF&}" + txt + r"{\c&H00FFFFFF&}")
                else:
                    parts.append(txt)
            line = " ".join(parts)
            events.append(
                f"Dialogue: 0,{fmt_ass_time(ev_start)},{fmt_ass_time(ev_end)},Default,,0,0,0,,{line}"
            )

    args.output_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    print(f"{args.output_ass} ({len(chunks)} lines, {len(events)} word events)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
