#!/usr/bin/env python3
"""Generate 4x1 contact-sheet preview strips for curating cohesive Shorts arcs."""

import argparse
import os
import re
import subprocess
import sys

from scan_clips import probe_clip


def safe_stem(filename: str) -> str:
    """Create a filesystem-safe ASCII/Unicode stem for sheet filenames."""
    stem = os.path.splitext(filename)[0]
    cleaned = re.sub(r'[\\/:*?"<>|#]+', "_", stem).strip(" _")
    return cleaned[:80] or "clip"


def make_sheet(
    clip_path: str,
    out_img: str,
    frames: int,
    thumb_w: int,
    thumb_h: int,
) -> float | None:
    """Extract evenly spaced frames from clip_path into a horizontal tile strip."""
    meta = probe_clip(clip_path)
    if not meta or meta["duration"] <= 0:
        return None
    dur = meta["duration"]
    fps_val = frames / dur
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        clip_path,
        "-vf",
        f"fps={fps_val:.5f},scale={thumb_w}:{thumb_h},tile={frames}x1",
        "-frames:v",
        "1",
        out_img,
        "-loglevel",
        "error",
    ]
    subprocess.run(cmd, check=True)
    return dur


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate contact-sheet preview strips for source clips.")
    parser.add_argument("--src", required=True, help="Directory containing source .mp4 clips")
    parser.add_argument("--out", required=True, help="Output directory for generated .jpg contact sheets")
    parser.add_argument("--clips", nargs="*", default=None, help="Explicit clip filenames (relative to --src)")
    parser.add_argument("--filter", dest="keyword", default="", help="Filename substring filter when --clips is omitted")
    parser.add_argument("--frames", type=int, default=4, help="Frames per contact sheet (default: 4)")
    parser.add_argument("--thumb-width", type=int, default=270, help="Single-frame width in px (default: 270)")
    parser.add_argument("--thumb-height", type=int, default=480, help="Single-frame height in px (default: 480)")
    parser.add_argument("--limit", type=int, default=0, help="Optional max number of clips to process (0 = unlimited)")
    args = parser.parse_args()

    if not os.path.isdir(args.src):
        print(f"Error: source directory not found: {args.src}", file=sys.stderr)
        return 1

    os.makedirs(args.out, exist_ok=True)
    kw = args.keyword.lower()

    if args.clips:
        targets = args.clips
    else:
        targets = [
            f
            for f in sorted(os.listdir(args.src))
            if f.lower().endswith(".mp4") and (not kw or kw in f.lower())
        ]

    if args.limit > 0:
        targets = targets[: args.limit]

    processed = 0
    for idx, fname in enumerate(targets, start=1):
        clip_path = os.path.join(args.src, fname)
        if not os.path.isfile(clip_path):
            print(f"[SKIP] Missing: {fname}", file=sys.stderr)
            continue
        out_img = os.path.join(args.out, f"{idx:03d}_{safe_stem(fname)}.jpg")
        dur = make_sheet(clip_path, out_img, args.frames, args.thumb_width, args.thumb_height)
        if dur is not None:
            processed += 1
            print(f"[{idx:03d}] {dur:5.2f}s | {fname} -> {out_img}")

    print(f"Generated {processed} contact sheet(s) in {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
