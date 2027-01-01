#!/usr/bin/env python3
"""Build 1080x1920 @ 60fps English TikTok montages from a JSON montage specification."""

import argparse
import json
import os
import subprocess
import sys
from typing import Any


def get_duration(path: str) -> float:
    """Read media duration in seconds via ffprobe."""
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", path],
        stderr=subprocess.DEVNULL,
    )
    return float(json.loads(out)["format"]["duration"])


def fmt_ass_time(sec: float) -> str:
    """Format seconds into ASS timestamp H:MM:SS.cc."""
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def write_ass(
    path: str,
    chapters: list[tuple[float, float, str, str]],
    reactions: list[tuple[float, float, str]],
    subtitles: list[tuple[float, float, str]],
) -> None:
    """Write ASS subtitle, reaction card, and optional chapter events."""
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Subtitle,Arial,88,&H00FFFFFF,&H000000FF,&H99000000,&H99000000,-1,0,0,0,100,100,0,0,4,16,0,2,50,50,230,1
Style: Chapter,Arial,38,&H00FFFFFF,&H000000FF,&HB8000000,&HB8000000,-1,0,0,0,100,100,1,0,4,14,0,8,40,40,85,1
Style: Reaction,Arial,46,&H0000D7FF,&H000000FF,&HC8000000,&HC8000000,-1,0,0,0,100,100,1,0,4,14,0,8,40,40,120,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for st, en, act_label, title in chapters:
        txt = f"{{\\c&HFC84C0&}}{act_label} {{\\c&HFFFFFF&}}| {title}"
        lines.append(f"Dialogue: 2,{fmt_ass_time(st)},{fmt_ass_time(en)},Chapter,,0,0,0,,{txt}\n")
    for st, en, text in reactions:
        lines.append(f"Dialogue: 2,{fmt_ass_time(st)},{fmt_ass_time(en)},Reaction,,0,0,0,,{text}\n")
    for st, en, text in subtitles:
        lines.append(f"Dialogue: 1,{fmt_ass_time(st)},{fmt_ass_time(en)},Subtitle,,0,0,0,,{text}\n")

    with open(path, "w", encoding="utf-8") as fp:
        fp.writelines(lines)


def escape_ffmpeg_filter_path(path: str) -> str:
    """Escape a filesystem path for FFmpeg's ass='...' filter argument."""
    return path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def build_montage(
    spec: dict[str, Any],
    src_dir: str,
    out_dir: str,
    scratch_dir: str,
    speed: float,
    encoder: str,
    show_chapters: bool,
    default_bar_color: str,
    dry_run: bool,
) -> str:
    """Build one montage MP4 from a spec object and return the output file path."""
    name = spec["name"]
    bar_color = spec.get("bar_color", default_bar_color)
    out_mp4 = os.path.join(out_dir, name)
    ass_path = os.path.join(scratch_dir, os.path.splitext(name)[0] + ".ass")

    clips_info: list[dict[str, Any]] = []
    t_cursor = 0.0

    for clip_spec in spec["clips"]:
        clip_path = os.path.join(src_dir, clip_spec["file"])
        if not os.path.isfile(clip_path):
            raise FileNotFoundError(f"Source clip not found: {clip_path}")
        raw_dur = get_duration(clip_path)
        s = float(clip_spec.get("start", 0.0))
        e = min(float(clip_spec.get("end", raw_dur)), raw_dur)
        if e <= s:
            raise ValueError(f"Invalid trim window [{s}, {e}] for clip {clip_spec['file']}")
        seg_dur = (e - s) / speed
        clips_info.append(
            {
                "path": clip_path,
                "start": s,
                "end": e,
                "tl_start": t_cursor,
                "tl_end": t_cursor + seg_dur,
            }
        )
        t_cursor += seg_dur

    total_dur = t_cursor
    print(f"[{name}] Total duration: {total_dur:.2f}s across {len(clips_info)} clip(s)")

    chapters: list[tuple[float, float, str, str]] = []
    reactions: list[tuple[float, float, str]] = []
    subtitles: list[tuple[float, float, str]] = []
    punches: list[float] = []

    for idx, clip_spec in enumerate(spec["clips"]):
        ci = clips_info[idx]
        s_trim = ci["start"]
        tl0 = ci["tl_start"]
        tl1 = ci["tl_end"]

        if show_chapters and "chapter" in clip_spec:
            act_label, title = clip_spec["chapter"]
            chapters.append((tl0 + 0.15, min(tl0 + 2.65, tl1 - 0.10), act_label, title))

        for r_st, r_dur, r_txt in clip_spec.get("reactions", []):
            st = tl0 + max(0.0, float(r_st) - s_trim) / speed
            en = min(st + float(r_dur) / speed, tl1 - 0.08)
            if en > st:
                reactions.append((st, en, r_txt))

        for s_st, s_en, s_txt in clip_spec.get("subs", []):
            st = tl0 + max(0.0, float(s_st) - s_trim) / speed
            en = min(tl0 + max(0.0, float(s_en) - s_trim) / speed, tl1 - 0.05)
            if en > st:
                subtitles.append((st, en, s_txt))

        for p_raw in clip_spec.get("punches", []):
            pt = tl0 + max(0.0, float(p_raw) - s_trim) / speed
            if tl0 <= pt <= tl1:
                punches.append(pt)

    os.makedirs(scratch_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    write_ass(ass_path, chapters, reactions, subtitles)

    # Dynamic punch-zoom (1.045x base) + micro camera shake
    zoom_terms = ["1.045"]
    dx_terms = ["0"]
    dy_terms = ["0"]
    for pt in punches:
        dt = f"(t-{pt:.3f})"
        gate = f"between(t,{pt:.3f},{pt + 0.45:.3f})"
        zoom_terms.append(f"if({gate},0.085*exp(-6*{dt}),0)")
        dx_terms.append(f"if({gate},10*sin(45*{dt})*exp(-6*{dt}),0)")
        dy_terms.append(f"if({gate},8*cos(52*{dt})*exp(-6*{dt}),0)")
    z_expr = "+".join(zoom_terms)
    dx_expr = "+".join(dx_terms)
    dy_expr = "+".join(dy_terms)

    inputs: list[str] = []
    filter_parts: list[str] = []
    concat_inputs: list[str] = []

    for i, ci in enumerate(clips_info):
        inputs.extend(["-i", ci["path"]])
        s, e = ci["start"], ci["end"]
        filter_parts.append(
            f"[{i}:v]trim=start={s:.3f}:end={e:.3f},setpts=(PTS-STARTPTS)/{speed},"
            f"fps=60,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1[v{i}];"
        )
        filter_parts.append(
            f"[{i}:a]atrim=start={s:.3f}:end={e:.3f},asetpts=PTS-STARTPTS,"
            f"atempo={speed},aresample=48000,aformat=channel_layouts=stereo[a{i}];"
        )
        concat_inputs.append(f"[v{i}][a{i}]")

    n = len(clips_info)
    ass_escaped = escape_ffmpeg_filter_path(os.path.abspath(ass_path))
    filter_parts.append(
        f"{''.join(concat_inputs)}concat=n={n}:v=1:a=1[vc][ac];"
        f"[vc]eq=contrast=1.06:saturation=1.12:brightness=0.01,"
        f"unsharp=5:5:0.5:5:5:0.0,vignette=PI/6,"
        f"crop=w='iw/({z_expr})':h='ih/({z_expr})':x='(iw-ow)/2+({dx_expr})':y='(ih-oh)/2+({dy_expr})',"
        f"scale=1080:1920:flags=lanczos,"
        f"ass='{ass_escaped}'[vsub];"
        f"color=c={bar_color}:s=1080x8:r=60[bar];"
        f"[vsub][bar]overlay=x='-W+(W*t/{total_dur:.3f})':y=0:shortest=1[vout];"
        f"[ac]loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    )

    if encoder == "nvenc":
        vcodec_args = [
            "-c:v", "h264_nvenc", "-preset", "p4", "-profile:v", "high",
            "-rc", "vbr", "-cq", "21", "-b:v", "8.5M", "-maxrate", "11M",
        ]
    else:
        vcodec_args = [
            "-c:v", "libx264", "-preset", "medium", "-profile:v", "high",
            "-crf", "19", "-maxrate", "11M", "-bufsize", "16M",
        ]

    cmd = [
        "ffmpeg",
        "-y",
        *inputs,
        "-filter_complex",
        "".join(filter_parts),
        "-map",
        "[vout]",
        "-map",
        "[aout]",
        *vcodec_args,
        "-pix_fmt",
        "yuv420p",
        "-r",
        "60",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        out_mp4,
    ]

    if dry_run:
        print(f"[{name}] DRY RUN OK")
        print(f"  ASS file : {ass_path}")
        print(f"  Out MP4  : {out_mp4}")
        print(f"  Encoder  : {encoder}")
        return out_mp4

    print(f"[{name}] Rendering with {encoder}...")
    subprocess.run(cmd, check=True)
    print(f"[{name}] Done -> {out_mp4}")
    return out_mp4


def load_specs(spec_path: str) -> list[dict[str, Any]]:
    """Load either {'montages': [...]} or a single montage dict or list from JSON."""
    with open(spec_path, "r", encoding="utf-8-sig") as fp:
        data = json.load(fp)
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "montages" in data:
        return list(data["montages"])
    if isinstance(data, dict) and "clips" in data:
        return [data]
    raise ValueError("Spec JSON must contain 'montages', 'clips', or a list of montage specs")


def main() -> int:
    parser = argparse.ArgumentParser(description="Render Santi TikTok 1080x1920@60fps montages from JSON specs.")
    parser.add_argument("--spec", required=True, help="Path to montage specification JSON file")
    parser.add_argument("--src", required=True, help="Directory containing source .mp4 clips")
    parser.add_argument("--out-dir", default="./output", help="Directory to write finished MP4 renders")
    parser.add_argument("--scratch-dir", default="./scratch", help="Directory to write temporary .ass subtitle files")
    parser.add_argument("--speed", type=float, default=1.10, help="Playback speed multiplier (default: 1.10)")
    parser.add_argument("--encoder", choices=["nvenc", "libx264"], default="nvenc", help="H.264 encoder (default: nvenc)")
    parser.add_argument("--show-chapters", action="store_true", help="Enable ACT chapter cards (disabled by default)")
    parser.add_argument("--bar-color", default="#FF2E93", help="Top progress bar hex color (default: #FF2E93)")
    parser.add_argument("--index", type=int, default=-1, help="Render only montage at 0-based index (-1 = all)")
    parser.add_argument("--dry-run", action="store_true", help="Validate clips and generate ASS without invoking FFmpeg")
    args = parser.parse_args()

    specs = load_specs(args.spec)
    if args.index >= 0:
        specs = [specs[args.index]]

    for spec in specs:
        build_montage(
            spec=spec,
            src_dir=args.src,
            out_dir=args.out_dir,
            scratch_dir=args.scratch_dir,
            speed=args.speed,
            encoder=args.encoder,
            show_chapters=args.show_chapters,
            default_bar_color=args.bar_color,
            dry_run=args.dry_run,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
