# Santi TikTok Montage Rules

1. **Source Preservation**: Never delete, edit, or overwrite downloaded original clips.
2. **Narrative Structure**: Combine 4–6 thematically matched clips (consistent setting, characters, and outfits) into a cohesive 60–75 second 3–4 act + post-credits montage. Trim out dead air and trailing Like/Subscribe icons cleanly.
3. **Creative Transformation**:
   - Playback speed: `1.10x` with natural pitch (`atempo=1.10`).
   - Visual treatment: subtle cinematic grade (`contrast=1.06`, `saturation=1.12`, `brightness=0.01`, `unsharp`, `vignette=PI/6`), `1.045x` base zoom, plus dynamic punch-zoom and micro camera shake on key comedic/scare beats.
   - Audio: preserve clean original audio only (no external SFX), normalized to `-14 LUFS` via `loudnorm`.
4. **100% English Overlays**:
   - All text must be English.
   - Top-edge progress bar (`0%` → `100%`).
   - Do **not** render Chapter Cards (`ACT 1`, `ACT 2`, ...) on top of the video unless explicitly requested.
   - Large bottom English subtitles (`~88px`, safe zone) and optional short top Reaction Cards (`~46px`), never overlapping and never covering faces.
5. **Render & QA**:
   - Export `1080x1920 @ 60fps` (`h264_nvenc` preferred, `libx264` fallback), `yuv420p`, `faststart`, AAC 48kHz stereo.
   - Mandatory 100% end-to-end visual + audio inspection before delivery.
