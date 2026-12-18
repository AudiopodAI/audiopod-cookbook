"""Make a karaoke (instrumental) track and an acapella (vocals) from a song.

    python recipes/karaoke/main.py song.mp3
    python recipes/karaoke/main.py https://example.com/song.mp3 --out song_karaoke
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
    parser = argparse.ArgumentParser(description="Split a song into vocals and instrumental.")
    parser.add_argument("source", help="local audio or video file, or a URL")
    parser.add_argument("--out", type=Path, default=Path("karaoke"), help="output folder")
    parser.add_argument("--timeout", type=int, default=900, help="seconds to wait for the job")
    args = parser.parse_args(argv)

    if not os.environ.get("AUDIOPOD_API_KEY"):
        sys.exit("Set AUDIOPOD_API_KEY. Create a key at https://go2.gg/ap-gh-keys")

    client = Client()
    print(f"Splitting {args.source} into vocals and instrumental...")
    # mode="two" returns a vocals stem and an instrumental stem.
    job = client.stem_extraction.separate(
        **source_kwargs(args.source, "file"),
        mode="two",
        wait_for_completion=True,
        timeout=args.timeout,
    )

    args.out.mkdir(parents=True, exist_ok=True)
    for stem, link in (job.get("download_urls") or {}).items():
        suffix = PurePosixPath(urlparse(link).path).suffix or ".wav"
        dest = args.out / f"{stem}{suffix}"
        download(link, dest)
        print(f"  {stem:<12} -> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
