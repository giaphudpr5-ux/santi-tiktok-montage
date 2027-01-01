#!/usr/bin/env python3
"""Scan a folder of Shorts MP4 clips using ffprobe and filter by resolution."""

import argparse
import json
import os
import subprocess
import sys
from typing import Any


def probe_clip(path: str) -> dict[str, Any] | None:
    """Return duration and video dimensions for a media file via ffprobe."""
    try:
        out = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                path,
            ],
            stderr=subprocess.DEVNULL,
        ).decode("utf-8", errors="replace")
        info = json.loads(out)
        video_streams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
        if not video_streams:
            return None
        vs = video_streams[0]
        return {
            "file": os.path.basename(path),
            "path": os.path.abspath(path),
            "duration": float(info["format"]["duration"]),
            "width": int(vs["width"]),
            "height": int(vs["height"]),
        }
    except (subprocess.CalledProcessError, KeyError, ValueError, json.JSONDecodeError):
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan and filter Shorts clips by resolution and keyword.")
    parser.add_argument("--src", required=True, help="Directory containing downloaded source .mp4 clips")
    parser.add_argument("--width", type=int, default=1080, help="Target video width (default: 1080)")
    parser.add_argument("--height", type=int, default=1920, help="Target video height (default: 1920)")
    parser.add_argument("--all-resolutions", action="store_true", help="Include clips of any resolution")
    parser.add_argument("--filter", dest="keyword", default="", help="Case-insensitive filename substring filter")
    parser.add_argument("--json-out", default="", help="Optional path to save matched clip metadata as JSON")
    args = parser.parse_args()

    if not os.path.isdir(args.src):
        print(f"Error: source directory not found: {args.src}", file=sys.stderr)
        return 1

    kw = args.keyword.lower()
    matched: list[dict[str, Any]] = []

    for fname in sorted(os.listdir(args.src)):
        if not fname.lower().endswith(".mp4"):
            continue
        if kw and kw not in fname.lower():
            continue
        meta = probe_clip(os.path.join(args.src, fname))
        if not meta:
            continue
        if not args.all_resolutions and (meta["width"] != args.width or meta["height"] != args.height):
            continue
        matched.append(meta)
        print(f"{meta['duration']:6.2f}s | {meta['width']}x{meta['height']} | {meta['file']}")

    print(f"\nMatched {len(matched)} clip(s) in {args.src}")

    if args.json_out:
        out_dir = os.path.dirname(os.path.abspath(args.json_out))
        os.makedirs(out_dir, exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as fp:
            json.dump(matched, fp, indent=2, ensure_ascii=False)
        print(f"Saved JSON index -> {args.json_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
