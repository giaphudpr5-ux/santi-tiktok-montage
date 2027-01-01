---
name: santi-tiktok-montage
description: >-
  Produce 60-75s vertical (1080x1920 @ 60fps) English TikTok comedy story montages from Santi Oficial YouTube Shorts. Use when downloading source Shorts, scanning/probing clip resolutions, generating contact sheets for arc curation, rendering FFmpeg NVENC montages with 1.10x speed, punch-zoom, micro camera shake, ASS subtitles, reaction cards, progress bar, and loudnorm audio, running QA checks, or delivering renders via Telegram.
---

# Santi TikTok Montage Production Skill

End-to-end production runbook for turning short Spanish-language comedy clips from `@SantiOficialll` into polished, original-feeling 60–75 second English TikTok montages (`1080x1920 @ 60fps`).

Read [workflow-rules.md](./references/workflow-rules.md) when you need exact ASS style parameters, FFmpeg filter specifications, or Telegram Bot API constraints.

## Workflow Steps

### 1. Source Acquisition & Asset Safety
- **Source channel**: `https://www.youtube.com/@SantiOficialll/shorts`
- **Download method**: Use the browser agent to download via `https://cnvmp3.com/v55` (**MP4**, **1080p**).
- **Non-destructive rule**: Never delete, modify, or overwrite original downloaded source `.mp4` files.

### 2. Scan & Filter Eligible Clips
Run [scan_clips.py](./scripts/scan_clips.py) to index vertical `1080x1920` clips and inspect exact durations:
```bash
python skills/santi-tiktok-montage/scripts/scan_clips.py --src "./Santi Oficial - Shorts"
```
Optionally filter by Spanish keyword in filename (e.g., `--filter HELADO` or `--filter PERRO`) and export JSON with `--json-out clips.json`.

### 3. Curate Story Arc via Contact Sheets
Generate 4-frame contact sheets for candidate clips with [make_contact_sheets.py](./scripts/make_contact_sheets.py):
```bash
python skills/santi-tiktok-montage/scripts/make_contact_sheets.py --src "./Santi Oficial - Shorts" --out "./scratch/sheets" --filter PERRO
```
Inspect the sheets visually and select **4–6 clips** that share the same theme, characters, outfits, and setting to form a cohesive **3–4 act + post-credits** arc (setup → escalation → twist/climax), targeting **60–75 seconds** after the `1.10x` speedup.
- Trim out dead waiting frames and trailing Like/Subscribe icons using exact `start` and `end` timestamps per clip.
- Never chop mid-gag or break musical climax continuity.

### 4. Author the Montage Spec JSON
Create a spec JSON following [sample_montage.json](./examples/sample_montage.json).
All on-screen text must be **100% English**:
- **`subs`**: `[start_sec, end_sec, "English line"]` relative to each raw clip's `0.0` timestamp (the builder automatically maps raw timestamps onto the `1.10x` concatenated timeline). Rendered at `88px` bold Arial in the lower safe zone.
- **`reactions`**: `[start_sec, duration_sec, "SHORT REACTION!"]` triggered on comedic peaks/twists in the top safe zone (`46px`). Keep text short and punchy; never overlap subtitles or cover faces.
- **`punches`**: `[beat_sec, ...]` timestamps in raw clip seconds where dynamic punch-zoom + micro camera shake triggers (`exp(-6*dt)` decay).
- **Chapter Cards**: Disabled by default per current production rules (enable only if explicitly requested with `--show-chapters`).

### 5. Render the Montage
Validate the FFmpeg filtergraph first with `--dry-run`, then render using NVIDIA NVENC (`h264_nvenc`, or `--encoder libx264` if no NVIDIA GPU is available):
```bash
python skills/santi-tiktok-montage/scripts/build_montage.py --spec montage.json --src "./Santi Oficial - Shorts" --out-dir "./output" --dry-run
python skills/santi-tiktok-montage/scripts/build_montage.py --spec montage.json --src "./Santi Oficial - Shorts" --out-dir "./output"
```
What the builder applies automatically:
1. Segment trim + `1.10x` speedup (`setpts=(PTS-STARTPTS)/1.10`, `atempo=1.10`) at `60fps`, `1080x1920`, `48kHz` stereo.
2. Subtle cinematic color grade (`contrast=1.06`, `saturation=1.12`, `brightness=0.01`, `unsharp`, `vignette=PI/6`).
3. Base `1.045x` crop-zoom + exponential punch-zoom and micro camera shake on `punches`.
4. ASS overlay (`Subtitle` + `Reaction`, plus optional `Chapter`).
5. Top-edge progress bar (`0%` → `100%`, `#FF2E93` by default).
6. Clean original audio normalized with `loudnorm=I=-14:TP=-1.5:LRA=11` (no external SFX).
7. H.264 High, `yuv420p`, `+faststart`, AAC 192k 48kHz stereo.

### 6. Mandatory 100% QA Review
Before delivering any render:
- Watch **100% of the final video** from start to finish with audio enabled.
- Verify no trailing Like/Subscribe frames leaked at clip seams.
- Verify subtitles and reaction cards sit cleanly inside safe zones without covering faces or colliding.
- Verify audio levels and `1.10x` pacing sound natural without clipping or desync.

### 7. Optional Telegram Delivery
Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`, then send via [telegram_deliver.py](./scripts/telegram_deliver.py):
```bash
python skills/santi-tiktok-montage/scripts/telegram_deliver.py --video "./output/Santi_Montage_EN_1.1x.mp4" --caption "New Santi TikTok Montage ready!" --compress-if-needed
```
Note: Standard Telegram Bot API caps uploads at **50 MB**. Passing `--compress-if-needed` automatically creates a `<49 MB` delivery copy via FFmpeg if the master render exceeds the limit.
