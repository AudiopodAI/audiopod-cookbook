"""Transcribe a recording and save it as SRT (or VTT) subtitles.

    python recipes/subtitles/main.py talk.mp4
    python recipes/subtitles/main.py https://example.com/episode.mp3 --format vtt --speakers
"""

import argparse
import os
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

from audiopod import Client


def source_kwargs(source, file_param):
    if source.startswith(("http://", "https://")):
        return {"url": source}
    if not Path(source).is_file():
        sys.exit(f"{source} is not a file or a URL")
    return {file_param: source}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Turn a recording into subtitles.")
    parser.add_argument("source", help="local audio or video file, or a URL")
    parser.add_argument("--format", choices=["srt", "vtt"], default="srt")
    parser.add_argument("--language", help="language code such as en; detected if left out")
    parser.add_argument("--speakers", action="store_true", help="label who is speaking")
    parser.add_argument("--out", type=Path, help="subtitle file (default: <source name>.<format>)")
    parser.add_argument("--timeout", type=int, default=900, help="seconds to wait for the job")
    args = parser.parse_args(argv)

    if not os.environ.get("AUDIOPOD_API_KEY"):
        sys.exit("Set AUDIOPOD_API_KEY. Create a key at https://go2.gg/ap-gh-keys")

    name = PurePosixPath(urlparse(args.source).path).stem or "subtitles"
    out = args.out or Path(f"{name}.{args.format}")

    client = Client()
    print(f"Transcribing {args.source}...")
    job = client.transcription.transcribe(
        **source_kwargs(args.source, "audio_file"),
        language=args.language,
        speaker_diarization=args.speakers,
        wait_for_completion=True,
        timeout=args.timeout,
    )
    subtitles = client.transcription.get_transcript(job["id"], format=args.format)
    out.write_text(subtitles, encoding="utf-8")
    print(f"Saved {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
