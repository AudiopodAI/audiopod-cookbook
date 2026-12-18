"""Transcribe every audio and video file in a folder.

All files are submitted first, so they are processed side by side, then each
transcript is saved as it finishes. Files that already have a transcript in the
output folder are skipped, so you can rerun it after an interruption.

    python recipes/batch-transcribe/main.py recordings/
    python recipes/batch-transcribe/main.py recordings/ --format srt --speakers --out transcripts/
"""

import argparse
import json
import os
import sys
from pathlib import Path

from audiopod import Client

MEDIA_SUFFIXES = {
    ".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".webm",
    ".mp4", ".mov", ".mkv",
}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Transcribe a folder of recordings.")
    parser.add_argument("folder", type=Path, help="folder with audio or video files")
    parser.add_argument("--format", choices=["txt", "srt", "vtt", "json"], default="txt")
    parser.add_argument("--language", help="language code such as en; detected if left out")
    parser.add_argument("--speakers", action="store_true", help="label who is speaking")
    parser.add_argument("--out", type=Path, help="output folder (default: <folder>/transcripts)")
    parser.add_argument("--timeout", type=int, default=900, help="seconds to wait for each job")
    args = parser.parse_args(argv)

    if not args.folder.is_dir():
        parser.error(f"{args.folder} is not a folder")
    if not os.environ.get("AUDIOPOD_API_KEY"):
        sys.exit("Set AUDIOPOD_API_KEY. Create a key at https://go2.gg/ap-gh-keys")

    out = args.out or args.folder / "transcripts"
    out.mkdir(parents=True, exist_ok=True)
    todo = [
        path
        for path in sorted(args.folder.iterdir())
        if path.is_file()
        and path.suffix.lower() in MEDIA_SUFFIXES
        and not (out / f"{path.stem}.{args.format}").exists()
    ]
    if not todo:
        print("Nothing to transcribe.")
        return 0

    client = Client()
    submitted = []
    for path in todo:
        job = client.transcription.transcribe(
            audio_file=str(path),
            language=args.language,
            speaker_diarization=args.speakers,
        )
        submitted.append((path, job.get("id") or job.get("job_id")))
        print(f"Submitted {path.name}")

    failed = 0
    for path, job_id in submitted:
        try:
            client.transcription.wait_for_completion(job_id, timeout=args.timeout)
        except Exception as exc:
            # One bad file should not lose the transcripts of the others.
            failed += 1
            print(f"  {path.name}: {exc}", file=sys.stderr)
            continue
        transcript = client.transcription.get_transcript(job_id, format=args.format)
        if not isinstance(transcript, str):
            transcript = json.dumps(transcript, indent=2, ensure_ascii=False)
        dest = out / f"{path.stem}.{args.format}"
        dest.write_text(transcript, encoding="utf-8")
        print(f"  {path.name} -> {dest}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
