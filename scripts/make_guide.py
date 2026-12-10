#!/usr/bin/env python3
"""
Generate pure, text-free, anti-aliased dual-tone composition guide PNGs
for fixed-line match-cut AI image generation (e.g. Doubao, Jimeng, Keling,
Nano Banana Pro, Midjourney, Flux).

IMPORTANT:
- Upload ONLY the clean dual-tone PNG (`*_light_*.png` or `*_dark_*.png`) to
  your AI image generator. Do NOT upload `*_ruler_*.png` — models will copy
  the colored line straight into your artwork.
- Use `light` (warm ivory top + neutral warm gray bottom) for bright day skies
  and clean studio backdrops.
- Use `dark` (deep obsidian top + light neutral gray bottom) for dusk/night
  shots so the reference image does not wash out your dark sky into muddy gray.

Zero third-party dependencies beyond numpy (writes standard 24-bit RGB PNG via
Python stdlib zlib + struct).
"""
from __future__ import annotations

import argparse
import math
import struct
import zlib
from pathlib import Path
import numpy as np

ASPECT_PRESETS: dict[str, tuple[int, int]] = {
    "16:9": (1920, 1080),
    "4:3": (1440, 1080),
    "9:16": (1080, 1920),
    "3:4": (1080, 1440),
    "1:1": (1080, 1080),
}

# Tuned low-chroma dual-tone palettes (high boundary clarity, low color cast)
PALETTES: dict[str, tuple[tuple[int, int, int], tuple[int, int, int]]] = {
    "light": ((239, 236, 228), (108, 106, 100)),  # Warm ivory sky / neutral warm gray fill
    "dark": ((18, 21, 28), (208, 205, 197)),      # Deep night sky / light neutral gray fill
}


def write_png_rgb(path: Path, rgb: np.ndarray) -> None:
    """Write uint8 (H, W, 3) array to a lossless PNG file using stdlib only."""
    h, w, c = rgb.shape
    assert c == 3 and rgb.dtype == np.uint8
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def signed_distance(
    shape: str,
    w: int,
    h: int,
    apex_ratio: float = 0.50,
    edge_ratio: float = 0.6713,
    circle_radius_ratio: float = 0.31,
) -> np.ndarray:
    """
    Return signed distance (in pixels) where:
      < 0 -> Zone A (sky / outer mask / left half)
      > 0 -> Zone B (subject fill / inner circle / right half)
    Default `arc` ratios match 1920x1080: y_apex=540px, y_edge=725px, R=2583.2px.
    """
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64) + 0.5

    if shape == "arc":
        cx = w * 0.5
        y_apex = h * apex_ratio
        y_edge = h * edge_ratio
        sag = max(1.0, y_edge - y_apex)
        half_w = w * 0.5
        radius = (half_w * half_w + sag * sag) / (2.0 * sag)
        cy = y_apex + radius
        # Inside circle (below arc) -> positive distance
        dist = radius - np.hypot(xx - cx, yy - cy)
        return dist

    if shape == "vertical":
        return xx - (w * 0.5)

    if shape == "diagonal":
        # Sweeps smoothly from bottom-left (0, 0.86*h) to top-right (w, 0.14*h)
        x1, y1 = 0.0, h * 0.86
        x2, y2 = float(w), h * 0.14
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        # Below the diagonal -> positive
        return ((xx - x1) * (-dy) + (yy - y1) * dx) / length

    if shape == "circle":
        cx, cy = w * 0.5, h * 0.5
        r = min(w, h) * circle_radius_ratio
        # Outer frame = Zone B (architecture / window frame), inner circle = Zone A (sky/view)
        return np.hypot(xx - cx, yy - cy) - r

    raise ValueError(f"Unsupported shape: {shape}")


def render_guide(
    shape: str,
    w: int,
    h: int,
    tone: str,
    apex_ratio: float,
    edge_ratio: float,
    circle_radius_ratio: float,
    ruler: bool = False,
) -> np.ndarray:
    sd = signed_distance(shape, w, h, apex_ratio, edge_ratio, circle_radius_ratio)
    # 1.5px smooth linear anti-aliasing band across boundary
    mask = np.clip(sd + 0.75, 0.0, 1.5) / 1.5
    c_a, c_b = PALETTES[tone]
    arr = np.empty((h, w, 3), dtype=np.float64)
    for ch in range(3):
        arr[:, :, ch] = c_a[ch] * (1.0 - mask) + c_b[ch] * mask

    if ruler:
        line_alpha = np.clip(2.2 - np.abs(sd), 0.0, 1.0)
        ruler_rgb = (224, 36, 154)  # High-visibility magenta QA reference line
        for ch in range(3):
            arr[:, :, ch] = arr[:, :, ch] * (1.0 - line_alpha) + ruler_rgb[ch] * line_alpha

    return np.clip(np.round(arr), 0, 255).astype(np.uint8)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate pure, text-free dual-tone fixed-line reference guide PNGs."
    )
    parser.add_argument(
        "--shape",
        choices=["arc", "vertical", "diagonal", "circle"],
        default="arc",
        help="Fixed composition geometry (default: arc).",
    )
    parser.add_argument(
        "--aspect",
        choices=list(ASPECT_PRESETS.keys()),
        default="16:9",
        help="Preset aspect ratio (default: 16:9).",
    )
    parser.add_argument("--width", type=int, default=0, help="Custom width in pixels (overrides --aspect).")
    parser.add_argument("--height", type=int, default=0, help="Custom height in pixels (overrides --aspect).")
    parser.add_argument(
        "--tone",
        choices=["light", "dark", "both"],
        default="both",
        help="Generate light-sky, dark-sky, or both dual-tone guides (default: both).",
    )
    parser.add_argument("--apex", type=float, default=0.50, help="[arc] Top apex Y ratio from top edge (default: 0.50).")
    parser.add_argument("--edge", type=float, default=0.6713, help="[arc] Left/right edge Y ratio (default: 0.6713).")
    parser.add_argument("--radius-ratio", type=float, default=0.31, help="[circle] Inner circle radius / min(W,H) (default: 0.31).")
    parser.add_argument(
        "--with-ruler",
        action="store_true",
        help="Also output a magenta-line *_ruler.png strictly for QA inspection (NEVER feed ruler PNG to AI!).",
    )
    parser.add_argument("-o", "--out-dir", type=Path, default=Path("out/guides"), help="Output directory.")
    args = parser.parse_args()

    w, h = ASPECT_PRESETS[args.aspect]
    if args.width > 0 and args.height > 0:
        w, h = args.width, args.height
    tag = f"{args.aspect.replace(':', 'x')}" if args.width == 0 else f"{w}x{h}"

    tones = ["light", "dark"] if args.tone == "both" else [args.tone]
    for tone in tones:
        img = render_guide(args.shape, w, h, tone, args.apex, args.edge, args.radius_ratio, ruler=False)
        out_path = args.out_dir / f"{args.shape}_guide_{tone}_{tag}.png"
        write_png_rgb(out_path, img)
        print(f"OK  {out_path}  ({w}x{h}, PURE dual-tone — safe to upload to AI)")

    if args.with_ruler:
        img_r = render_guide(args.shape, w, h, "light", args.apex, args.edge, args.radius_ratio, ruler=True)
        r_path = args.out_dir / f"{args.shape}_guide_ruler_QA_ONLY_{tag}.png"
        write_png_rgb(r_path, img_r)
        print(f"QA  {r_path}  (FOR VISUAL AUDIT ONLY — DO NOT upload to AI image generator!)")

    if args.shape == "arc":
        sag = h * (args.edge - args.apex)
        half_w = w * 0.5
        radius = (half_w * half_w + sag * sag) / (2.0 * sag)
        print(f"Arc geometry: cx={half_w:.1f}px, y_apex={h * args.apex:.1f}px, y_edge={h * args.edge:.1f}px, R={radius:.1f}px")


if __name__ == "__main__":
    main()
