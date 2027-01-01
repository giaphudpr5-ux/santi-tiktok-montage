# Santi TikTok Montage — Technical Reference

## 1. Timeline & Creative Specs

| Parameter | Value | Notes |
| :--- | :--- | :--- |
| Target Runtime | `60–75s` | Measured after `1.10x` speedup across 4–6 clips |
| Resolution | `1080x1920` (9:16 vertical) | `setsar=1`, Lanczos scaling |
| Frame Rate | `60 fps` | Constant frame rate (`-r 60`) |
| Speedup | `1.10x` | Video `setpts=(PTS-STARTPTS)/1.10`, Audio `atempo=1.10` |
| Base Crop/Zoom | `1.045x` | Reframed center crop |
| Punch-Zoom | `+0.085 * exp(-6 * dt)` | `0.45s` window per beat |
| Micro Camera Shake | `dx = 10*sin(45*dt)*exp(-6*dt)`, `dy = 8*cos(52*dt)*exp(-6*dt)` | Synchronized with punch-zoom beats |
| Color Grade | `eq=contrast=1.06:saturation=1.12:brightness=0.01`, `unsharp=5:5:0.5:5:5:0.0`, `vignette=PI/6` | Subtle cinematic pop |
| Progress Bar | `1080x8` top edge (`y=0`) | Animates `0%` → `100%`, default `#FF2E93` |
| Audio | Clean original audio, `loudnorm=I=-14:TP=-1.5:LRA=11` | AAC `192k`, `48000 Hz`, stereo; **no external SFX** |
| Video Codec | `h264_nvenc` (`-preset p4 -rc vbr -cq 21 -b:v 8.5M -maxrate 11M`) | CPU fallback: `libx264` (`-preset medium -crf 19`) |
| Container Flags | `-pix_fmt yuv420p -movflags +faststart` | TikTok / iOS Safari / Telegram friendly |

## 2. ASS Subtitle & Overlay Styles (`1080x1920` PlayRes)

- **Subtitle** (`MarginV=230`, `Alignment=2` bottom-center):
  - Font: `Arial`, Bold, Size `88`, White (`&H00FFFFFF&`), soft dark pill/shadow (`BorderStyle=4`, `Outline=16`).
- **Reaction** (`MarginV=120`, `Alignment=8` top-center):
  - Font: `Arial`, Bold, Size `46`, Gold (`&H0000D7FF&`), dark backing (`BorderStyle=4`, `Outline=14`).
- **Chapter** (optional, disabled by default; `MarginV=85`, `Alignment=8`):
  - Font: `Arial`, Bold, Size `38`, `ACT N | TITLE`.

## 3. Timestamp Mapping Convention

In montage JSON specs, every clip's `punches`, `reactions`, and `subs` are authored in **raw source clip seconds** (`0.0` = start of that `.mp4` file, before `start` trim or `1.10x` speedup — wait: note how `build_montage.py` offsets them):
- `build_montage.py` computes each clip's timeline start `tl0` after trimming `[start, end]`:
  - `timeline_time = tl0 + (raw_time - clip_start) / speed`
- That means whether you trim the front (`start > 0`) or start at `0.0`, authoring `subs`/`punches`/`reactions` using raw timestamps from the source file maps accurately onto the final montage timeline!

## 4. Telegram Delivery & Scheduling

- Standard Telegram Bot API `sendVideo` / `sendDocument` file size limit is **50 MB**.
- High-bitrate `1080x1920 @ 60fps` renders (~75s at 8.5 Mbps) are typically **70–95 MB**, so `telegram_deliver.py --compress-if-needed` computes a target video bitrate from the probe duration (`target_mb=46`) and writes a temporary Telegram-ready MP4 while keeping the master render untouched.
- For daily 17:00 automated delivery, schedule `telegram_deliver.py` via Windows Task Scheduler, cron, or your assistant's `/schedule` command.
