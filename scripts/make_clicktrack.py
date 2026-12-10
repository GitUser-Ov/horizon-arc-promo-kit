#!/usr/bin/env python3
"""
make_clicktrack.py — Render a metronome click-track verification MP3/WAV from ANY edited beats JSON.

License: MIT (100% free for personal and commercial open-source use).
Use this right after manually or agent-editing timestamps in beats.json to verify every cut by ear.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from analyze_beats import render_clicktrack  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description="根据任意鼓点 JSON 在本地音乐上叠加滴声验拍（MIT 开源）")
    p.add_argument("-i", "--input", required=True, help="本地音频或视频路径")
    p.add_argument("-b", "--beats-json", required=True, help="鼓点切点 JSON 路径（由 analyze_beats.py 生成或手动微调）")
    p.add_argument("-o", "--out", required=True, help="输出验拍音频路径（.mp3 / .wav / .m4a）")
    p.add_argument("--click-gain", type=float, default=0.48, help="滴声音量（默认 0.48）")
    p.add_argument("--music-gain", type=float, default=0.72, help="原音乐音量（默认 0.72）")
    args = p.parse_args()

    with open(args.beats_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    cuts = data["cuts"] if isinstance(data, dict) and "cuts" in data else data
    params = data.get("params", {}) if isinstance(data, dict) else {}
    start = params.get("start_sec") or None
    end = params.get("end_sec")

    render_clicktrack(
        audio_path=args.input,
        cuts=cuts,
        out_path=args.out,
        start=start,
        end=end,
        click_gain=args.click_gain,
        music_gain=args.music_gain,
    )
    print(json.dumps({"ok": True, "cuts": len(cuts), "out": os.path.abspath(args.out)}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
