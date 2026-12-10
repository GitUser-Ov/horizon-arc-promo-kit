#!/usr/bin/env python3
"""
Visual alignment & start-freeze QA tool for fixed-line match-cut AI assets.

Supports two subcommands:
  1. `frames`: Overlay the exact target magenta reference line onto a folder of
     generated first-frame images (`png/jpg/webp`) and save a clean grid sheet
     plus an optional blended average proof PNG.
  2. `clips`:  Sample 4 timestamps (default 0.2s, 1.5s, 3.0s, 4.5s) from each
     generated video clip (`mp4/mov/webm`), overlay the target reference line
     so any camera tilt/zoom/drift stands out immediately, AND automatically
     measure static leading freeze frames (common AI video artifact, e.g. a
     0.65s hold at start) recommending an exact `trim_start_sec` JSON report.

Requires: numpy, pillow (and ffmpeg in PATH for `clips`).
Open-source font compliant: searches only Noto / Source Han fonts (or Pillow's
built-in bitmap default / user-supplied `--font`).
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
import numpy as np

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow is required for audit_arc.py. Install it with: pip install pillow")

# Import matching signed_distance geometry from sibling make_guide.py
sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_guide import signed_distance  # noqa: E402

IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
VID_EXTS = {".mp4", ".mov", ".mkv", ".webm"}
MAGENTA = np.array([236, 36, 168], dtype=np.float32)


def load_open_font(size: int, font_path: str | None = None) -> ImageFont.ImageFont:
    candidates = []
    if font_path:
        candidates.append(Path(font_path))
    candidates += [
        Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/noto/NotoSansSC-Regular.ttf"),
        Path("/Library/Fonts/NotoSansSC-Regular.ttf"),
    ]
    for p in candidates:
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def overlay_line(
    rgb: np.ndarray,
    shape: str,
    apex: float,
    edge: float,
    radius_ratio: float,
    thickness: float = 1.9,
) -> np.ndarray:
    h, w = rgb.shape[:2]
    sd = signed_distance(shape, w, h, apex, edge, radius_ratio)
    alpha = np.clip(thickness - np.abs(sd), 0.0, 1.0).astype(np.float32)[:, :, None]
    out = rgb.astype(np.float32) * (1.0 - alpha) + MAGENTA * alpha
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def fit_cover(im: Image.Image, tw: int, th: int) -> Image.Image:
    sw, sh = im.size
    if sw == tw and sh == th:
        return im
    scale = max(tw / sw, th / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    return resized.crop((x0, y0, x0 + tw, y0 + th))


def draw_badge(im: Image.Image, text: str, font: ImageFont.ImageFont, color=(240, 252, 160)) -> Image.Image:
    d = ImageDraw.Draw(im, "RGBA")
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.rectangle([6, 6, 18 + tw, 14 + th], fill=(12, 16, 24, 200))
    d.text((12, 9), text, fill=color, font=font)
    return im


def run_frames(args: argparse.Namespace) -> None:
    files = sorted(p for p in args.input.iterdir() if p.is_file() and p.suffix.lower() in IMG_EXTS)
    if not files:
        sys.exit(f"No image files found in {args.input}")

    tw, th = args.tile_w, args.tile_h
    cols = min(args.cols, len(files))
    rows = math.ceil(len(files) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (15, 20, 28))
    font = load_open_font(max(13, th // 16), args.font)
    stack = np.zeros((th, tw, 3), dtype=np.float64)

    for idx, f in enumerate(files):
        im = fit_cover(Image.open(f).convert("RGB"), tw, th)
        arr = np.array(im)
        stack += arr.astype(np.float64)
        marked = Image.fromarray(overlay_line(arr, args.shape, args.apex, args.edge, args.radius_ratio))
        draw_badge(marked, f.stem[:28], font)
        r, c = divmod(idx, cols)
        sheet.paste(marked, (c * tw, r * th))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out, quality=92)
    print(f"OK  Frame grid ({len(files)} images) -> {args.out}")

    if args.avg_out:
        avg_rgb = np.clip(np.round(stack / len(files)), 0, 255).astype(np.uint8)
        avg_marked = overlay_line(avg_rgb, args.shape, args.apex, args.edge, args.radius_ratio, thickness=1.6)
        side = np.concatenate([avg_rgb, avg_marked], axis=1)
        args.avg_out.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(side).save(args.avg_out)
        print(f"OK  Stacked average proof -> {args.avg_out}")


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        text=True,
    )
    return float(out.strip())


def detect_leading_freeze(path: Path, sample_fps: int = 20, max_scan_sec: float = 2.0, diff_thresh: float = 1.15) -> float:
    """
    Detect initial static hold frames in AI-generated clips (e.g. a 0.65s frozen
    first frame before motion starts). Returns recommended trim_start_sec.
    """
    w, h = 160, 90
    cmd = [
        "ffmpeg", "-v", "error", "-t", f"{max_scan_sec:.2f}", "-i", str(path),
        "-vf", f"fps={sample_fps},scale={w}:{h},format=gray",
        "-f", "rawvideo", "pipe:1",
    ]
    raw = subprocess.check_output(cmd)
    frame_bytes = w * h
    n = len(raw) // frame_bytes
    if n < 3:
        return 0.0
    frames = np.frombuffer(raw[: n * frame_bytes], dtype=np.uint8).reshape(n, h, w).astype(np.float32)
    ref = frames[0]
    for i in range(1, n):
        mad = float(np.mean(np.abs(frames[i] - ref)))
        if mad >= diff_thresh:
            # Tiny 1-frame pad once real motion kicks in
            return 0.0 if i <= 2 else round(i / sample_fps, 2)
    return round((n - 1) / sample_fps, 2)


def extract_frame_rgb(path: Path, sec: float, tw: int, th: int) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-ss", f"{sec:.3f}", "-i", str(path),
        "-frames:v", "1",
        "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th},format=rgb24",
        "-f", "rawvideo", "pipe:1",
    ]
    raw = subprocess.check_output(cmd)
    if len(raw) != tw * th * 3:
        return np.zeros((th, tw, 3), dtype=np.uint8)
    return np.frombuffer(raw, dtype=np.uint8).reshape(th, tw, 3).copy()


def run_clips(args: argparse.Namespace) -> None:
    files = sorted(p for p in args.input.iterdir() if p.is_file() and p.suffix.lower() in VID_EXTS)
    if not files:
        sys.exit(f"No video clips found in {args.input}")

    stamps = [float(s.strip()) for s in args.times.split(",") if s.strip()]
    tw, th = args.tile_w, args.tile_h
    cols = len(stamps)
    rows = len(files)
    sheet = Image.new("RGB", (cols * tw, rows * th), (15, 20, 28))
    font = load_open_font(max(13, th // 15), args.font)
    stack = np.zeros((th, tw, 3), dtype=np.float64)
    report = []

    for r_idx, f in enumerate(files):
        dur = probe_duration(f)
        freeze = detect_leading_freeze(f)
        status = "OK" if freeze < 0.25 else f"TRIM_START>={freeze:.2f}s"
        print(f"  {f.name:28s}  dur={dur:5.2f}s  leading_freeze={freeze:4.2f}s  [{status}]")
        report.append({
            "file": f.name,
            "duration_sec": round(dur, 3),
            "leading_freeze_sec": freeze,
            "recommended_trim_start_sec": freeze if freeze >= 0.25 else 0.0,
            "note": "Initial static hold detected; trim before cutting on beat." if freeze >= 0.25 else "Instant motion.",
        })
        for c_idx, ts in enumerate(stamps):
            clamped = min(ts, max(0.0, dur - 0.12))
            arr = extract_frame_rgb(f, clamped, tw, th)
            if c_idx == min(1, cols - 1):
                stack += arr.astype(np.float64)
            marked = Image.fromarray(overlay_line(arr, args.shape, args.apex, args.edge, args.radius_ratio))
            label = f"{f.stem[:18]} @ {clamped:.1f}s"
            if c_idx == 0 and freeze >= 0.25:
                label += f" [HOLD {freeze:.2f}s]"
                draw_badge(marked, label, font, color=(255, 168, 152))
            else:
                draw_badge(marked, label, font)
            sheet.paste(marked, (c_idx * tw, r_idx * th))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out, quality=90)
    print(f"OK  Clip temporal audit ({len(files)} clips x {cols} stamps) -> {args.out}")

    if args.report_json:
        args.report_json.parent.mkdir(parents=True, exist_ok=True)
        args.report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"OK  Freeze/duration report JSON -> {args.report_json}")

    if args.avg_out:
        avg_rgb = np.clip(np.round(stack / len(files)), 0, 255).astype(np.uint8)
        avg_marked = overlay_line(avg_rgb, args.shape, args.apex, args.edge, args.radius_ratio, thickness=1.6)
        side = np.concatenate([avg_rgb, avg_marked], axis=1)
        args.avg_out.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(side).save(args.avg_out)
        print(f"OK  Stacked average proof -> {args.avg_out}")


def add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("-i", "--input", type=Path, required=True, help="Directory of frames or video clips.")
    p.add_argument("-o", "--out", type=Path, required=True, help="Output contact-sheet PNG/JPG path.")
    p.add_argument("--avg-out", type=Path, default=None, help="Optional stacked average alignment proof PNG.")
    p.add_argument("--shape", choices=["arc", "vertical", "diagonal", "circle"], default="arc")
    p.add_argument("--apex", type=float, default=0.50, help="[arc] Top apex Y ratio (default: 0.50).")
    p.add_argument("--edge", type=float, default=0.6713, help="[arc] Left/right edge Y ratio (default: 0.6713).")
    p.add_argument("--radius-ratio", type=float, default=0.31, help="[circle] Inner circle radius ratio.")
    p.add_argument("--tile-w", type=int, default=480, help="Tile width in pixels (default: 480).")
    p.add_argument("--tile-h", type=int, default=270, help="Tile height in pixels (default: 270).")
    p.add_argument("--font", type=str, default=None, help="Optional path to an open-source TTF/TTC font.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Overlay fixed-line reference geometry & detect frozen starts.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    pf = sub.add_parser("frames", help="Audit generated first-frame images.")
    add_common(pf)
    pf.add_argument("--cols", type=int, default=4, help="Grid columns (default: 4).")
    pf.set_defaults(func=run_frames)

    pc = sub.add_parser("clips", help="Audit generated video clips for arc drift & initial freeze frames.")
    add_common(pc)
    pc.add_argument("--times", type=str, default="0.2,1.5,3.0,4.5", help="Comma-separated sample seconds.")
    pc.add_argument("--report-json", type=Path, default=None, help="Optional JSON summary with recommended trim_start_sec.")
    pc.set_defaults(func=run_clips)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
