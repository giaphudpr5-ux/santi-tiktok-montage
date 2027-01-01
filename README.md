# Santi TikTok Montage Skill (`santi-tiktok-montage`)

An Antigravity plugin/skill and standalone Python + FFmpeg pipeline for turning Spanish-language comedy Shorts from `@SantiOficialll` into polished, original-feeling **1080×1920 @ 60fps** English TikTok story montages.

## What's Inside

```text
santi-tiktok-skill/
├── plugin.json                                     # Antigravity plugin manifest
├── rules/
│   └── AGENTS.md                                   # Production guardrails
└── skills/
    └── santi-tiktok-montage/
        ├── SKILL.md                                # AI agent runbook
        ├── references/
        │   └── workflow-rules.md                   # Technical & ASS style spec
        ├── examples/
        │   └── sample_montage.json                 # Montage JSON schema example
        └── scripts/
            ├── scan_clips.py                       # Probe & filter 1080x1920 clips
            ├── make_contact_sheets.py              # Generate 4x1 preview strips
            ├── build_montage.py                    # FFmpeg NVENC/x264 montage renderer
            └── telegram_deliver.py                 # Telegram Bot delivery (+ auto-compress <=49MB)
```

## Key Pipeline Features

- **Cohesive Story Montages (60–75s)**: Chains 4–6 thematically matched Shorts into a 3–4 act + post-credits narrative with clean trims (no trailing Like/Subscribe frames).
- **Anti-"Unoriginal Content" Transform**:
  - `1.10x` natural-pitch speedup (`setpts` + `atempo`)
  - Cinematic color grade (`eq`, `unsharp`, `vignette`) + `1.045x` base crop
  - Beat-synced **Dynamic Punch-Zoom & Micro Camera Shake** (`exp(-6*dt)` decay)
  - Loudness-normalized clean original audio (`loudnorm -14 LUFS`, no external SFX)
- **100% English Safe-Zone Overlays**: Large (`88px`) bottom subtitles, punchy top Reaction Cards, and a `0%` → `100%` top progress bar.
- **Hardware-Accelerated Export**: `1080x1920 @ 60fps` via `h264_nvenc` (with `--encoder libx264` CPU fallback).
- **Telegram Delivery**: Pure-stdlib Bot API uploader with automatic `<49 MB` compression option when master renders exceed Telegram's 50 MB bot limit.

## Requirements

- **Python** 3.10+
- **FFmpeg & FFprobe** on `PATH` (full build with `libass` / `ass` filter; NVIDIA GPU + `h264_nvenc` recommended, or pass `--encoder libx264`)

## Quick Start (Standalone CLI)

1. **Scan your source Shorts folder** for `1080x1920` vertical clips:
   ```bash
   python skills/santi-tiktok-montage/scripts/scan_clips.py --src "./Santi Oficial - Shorts"
   ```

2. **Generate 4-frame contact sheets** for visual selection:
   ```bash
   python skills/santi-tiktok-montage/scripts/make_contact_sheets.py --src "./Santi Oficial - Shorts" --out "./scratch/sheets" --filter PERRO
   ```

3. **Create your montage spec JSON** (see `skills/santi-tiktok-montage/examples/sample_montage.json`) and dry-run / render:
   ```bash
   python skills/santi-tiktok-montage/scripts/build_montage.py \
     --spec my_montage.json \
     --src "./Santi Oficial - Shorts" \
     --out-dir "./output"
   ```
   Use `--encoder libx264` if rendering on CPU without an NVIDIA GPU.

4. **(Optional) Send to Telegram**:
   ```bash
   export TELEGRAM_BOT_TOKEN="your-bot-token"
   export TELEGRAM_CHAT_ID="your-chat-id"
   python skills/santi-tiktok-montage/scripts/telegram_deliver.py \
     --video "./output/Santi_Montage_EN_1.1x.mp4" \
     --compress-if-needed
   ```

## Installing in Antigravity

Copy or clone this repository into your workspace `.agents/plugins/santi-tiktok-montage/` or global `~/.gemini/config/plugins/santi-tiktok-montage/` directory. Antigravity will automatically discover `plugin.json`, `rules/AGENTS.md`, and the `santi-tiktok-montage` skill.

## License

MIT
