#!/usr/bin/env python3
"""Deliver finished TikTok montage videos via the Telegram Bot API (stdlib only)."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import uuid

MAX_BOT_API_BYTES = 49 * 1024 * 1024  # Safe ceiling under Telegram's 50 MB Bot API limit


def get_duration(path: str) -> float:
    """Return media duration in seconds via ffprobe."""
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", path],
        stderr=subprocess.DEVNULL,
    )
    return float(json.loads(out)["format"]["duration"])


def compress_for_telegram(src_mp4: str, dst_mp4: str, target_mb: float = 46.0) -> str:
    """Create a size-capped H.264 MP4 copy so it fits within Telegram's 50 MB Bot API limit."""
    dur = max(get_duration(src_mp4), 1.0)
    total_kbps = int((target_mb * 8 * 1024) / dur)
    audio_kbps = 128
    video_kbps = max(800, total_kbps - audio_kbps)

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        src_mp4,
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-profile:v",
        "high",
        "-b:v",
        f"{video_kbps}k",
        "-maxrate",
        f"{int(video_kbps * 1.2)}k",
        "-bufsize",
        f"{video_kbps * 2}k",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        f"{audio_kbps}k",
        "-movflags",
        "+faststart",
        dst_mp4,
    ]
    subprocess.run(cmd, check=True)
    return dst_mp4


def build_multipart_body(fields: dict[str, str], file_field: str, file_path: str) -> tuple[bytes, str]:
    """Encode a multipart/form-data payload without external dependencies."""
    boundary = f"----AntigravityBoundary{uuid.uuid4().hex}"
    chunks: list[bytes] = []

    for key, val in fields.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode("utf-8"))
        chunks.append(f"{val}\r\n".encode("utf-8"))

    filename = os.path.basename(file_path)
    chunks.append(f"--{boundary}\r\n".encode("utf-8"))
    chunks.append(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'.encode("utf-8")
    )
    chunks.append(b"Content-Type: video/mp4\r\n\r\n")
    with open(file_path, "rb") as fp:
        chunks.append(fp.read())
    chunks.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))

    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def send_telegram_video(token: str, chat_id: str, video_path: str, caption: str) -> dict:
    """Upload a video via Telegram Bot API sendVideo."""
    url = f"https://api.telegram.org/bot{token}/sendVideo"
    fields = {
        "chat_id": chat_id,
        "supports_streaming": "true",
    }
    if caption:
        fields["caption"] = caption

    body, content_type = build_multipart_body(fields, "video", video_path)
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": content_type,
            "Content-Length": str(len(body)),
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Send a finished TikTok MP4 via Telegram Bot API.")
    parser.add_argument("--video", required=True, help="Path to finished .mp4 file")
    parser.add_argument("--caption", default="", help="Optional Telegram caption")
    parser.add_argument("--token", default=os.environ.get("TELEGRAM_BOT_TOKEN", ""), help="Telegram Bot Token")
    parser.add_argument("--chat-id", default=os.environ.get("TELEGRAM_CHAT_ID", ""), help="Target Telegram Chat ID")
    parser.add_argument(
        "--compress-if-needed",
        action="store_true",
        help="Create a temporary <=46 MB copy if the master MP4 exceeds Telegram's 50 MB Bot API limit",
    )
    parser.add_argument("--dry-run", action="store_true", help="Inspect file size and print plan without uploading")
    args = parser.parse_args()

    if not os.path.isfile(args.video):
        print(f"Error: video file not found: {args.video}", file=sys.stderr)
        return 1

    size_bytes = os.path.getsize(args.video)
    size_mb = size_bytes / (1024 * 1024)
    print(f"Video: {args.video} ({size_mb:.2f} MB)")

    if args.dry_run:
        needs_compress = size_bytes > MAX_BOT_API_BYTES
        print(f"DRY RUN OK | exceeds_bot_limit={needs_compress} | compress_if_needed={args.compress_if_needed}")
        return 0

    if not args.token or not args.chat_id:
        print("Error: set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID (or pass --token and --chat-id).", file=sys.stderr)
        return 1

    upload_path = args.video
    temp_file = None

    try:
        if size_bytes > MAX_BOT_API_BYTES:
            if not args.compress_if_needed:
                print(
                    f"Error: file is {size_mb:.2f} MB, exceeding Telegram Bot API's 50 MB limit. "
                    "Pass --compress-if-needed to create a compressed delivery copy.",
                    file=sys.stderr,
                )
                return 1
            fd, temp_file = tempfile.mkstemp(suffix="_tg.mp4")
            os.close(fd)
            print("File exceeds 49 MB; creating compressed Telegram delivery copy...")
            upload_path = compress_for_telegram(args.video, temp_file)
            print(f"Compressed size: {os.path.getsize(upload_path) / (1024 * 1024):.2f} MB")

        res = send_telegram_video(args.token, args.chat_id, upload_path, args.caption)
        if not res.get("ok"):
            print(f"Telegram API error: {res}", file=sys.stderr)
            return 1
        print("Telegram delivery succeeded.")
        return 0
    except urllib.error.HTTPError as exc:
        print(f"HTTP error {exc.code}: {exc.read().decode('utf-8', errors='replace')}", file=sys.stderr)
        return 1
    finally:
        if temp_file and os.path.exists(temp_file):
            os.remove(temp_file)


if __name__ == "__main__":
    raise SystemExit(main())
