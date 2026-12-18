"""Remove background noise from a recording.

    python recipes/clean-up-audio/main.py voice-memo.m4a
    python recipes/clean-up-audio/main.py interview.mp4 --mode ultra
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
    parser = argparse.ArgumentParser(description="Clean up a noisy recording.")
    parser.add_argument("source", help="local audio or video file, or a URL")
    parser.add_argument(
        "--mode",
        choices=["balanced", "studio", "ultra"],
        help="balanced is fastest, studio (the default) is broadcast quality, ultra is highest fidelity",
    )
    parser.add_argument("--out", type=Path, default=Path("."), help="output folder")
    parser.add_argument("--timeout", type=int, default=900, help="seconds to wait for the job")
    args = parser.parse_args(argv)

    if not os.environ.get("AUDIOPOD_API_KEY"):
        sys.exit("Set AUDIOPOD_API_KEY. Create a key at https://go2.gg/ap-gh-keys")

    client = Client()
    print(f"Cleaning up {args.source}...")
    job = client.denoiser.denoise(
        **source_kwargs(args.source, "file"),
        mode=args.mode,
        wait_for_completion=True,
        timeout=args.timeout,
    )

    name = PurePosixPath(urlparse(args.source).path).stem or "recording"
    args.out.mkdir(parents=True, exist_ok=True)
    # A video input also comes back as a video with the cleaned audio.
    for key, label in (("output_url", "clean"), ("video_output_url", "clean_video")):
        link = job.get(key)
        if not link:
            continue
        suffix = PurePosixPath(urlparse(link).path).suffix or ".wav"
        dest = args.out / f"{name}_{label}{suffix}"
        download(link, dest)
        print(f"Saved {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
