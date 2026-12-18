"""Split a podcast or interview into one audio file per speaker.

    python recipes/split-speakers/main.py interview.mp3 --speakers 2
    python recipes/split-speakers/main.py https://example.com/panel.mp3 --min-speakers 2 --max-speakers 4
"""

import argparse
import os
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

import requests
from audiopod import Client


def source_kwargs(source, file_param):
    if source.startswith(("http://", "https://")):
        return {"url": source}
    if not Path(source).is_file():
        sys.exit(f"{source} is not a file or a URL")
    return {file_param: source}


def download(url, dest):
    with requests.get(url, stream=True, timeout=120) as resp:
        resp.raise_for_status()
        with open(dest, "wb") as fh:
            for chunk in resp.iter_content(chunk_size=1 << 16):
                fh.write(chunk)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Save one audio file per speaker.")
    parser.add_argument("source", help="local audio or video file, or a URL")
    parser.add_argument("--speakers", type=int, help="exact number of speakers, if you know it")
    parser.add_argument("--min-speakers", type=int, help="fewest speakers to expect")
    parser.add_argument("--max-speakers", type=int, help="most speakers to expect")
    parser.add_argument(
        "--overlap",
        choices=["separate", "duplicate", "exclusive"],
        help="crosstalk: isolate each voice, keep it in every track, or only in the main speaker's track",
    )
    parser.add_argument("--out", type=Path, default=Path("speakers"), help="output folder")
    parser.add_argument("--timeout", type=int, default=1800, help="seconds to wait for the job")
    args = parser.parse_args(argv)

    if not os.environ.get("AUDIOPOD_API_KEY"):
        sys.exit("Set AUDIOPOD_API_KEY. Create a key at https://go2.gg/ap-gh-keys")

    client = Client()
    print(f"Separating speakers in {args.source}...")
    job = client.speaker.extract(
        **source_kwargs(args.source, "audio_file"),
        num_speakers=args.speakers,
        min_speakers=args.min_speakers,
        max_speakers=args.max_speakers,
        overlap_mode=args.overlap,
        wait_for_completion=True,
        timeout=args.timeout,
    )

    args.out.mkdir(parents=True, exist_ok=True)
    for speaker in job["result"]["speakers"]:
        link = speaker["download_url"]
        suffix = PurePosixPath(urlparse(link).path).suffix or ".wav"
        dest = args.out / f"{speaker['label']}{suffix}"
        download(link, dest)
        print(f"  {speaker['label']:<12} -> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
