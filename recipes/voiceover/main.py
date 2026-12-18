"""Voice over a script with text to speech.

    python recipes/voiceover/main.py script.txt
    python recipes/voiceover/main.py --text "Welcome to the show." --voice 368 --format wav
"""

import argparse
import os
import sys
from pathlib import Path

import requests
from audiopod import Client

MAX_CHARS = 20_000  # per request; split longer scripts into parts


def download(url, dest):
    with requests.get(url, stream=True, timeout=120) as resp:
        resp.raise_for_status()
        with open(dest, "wb") as fh:
            for chunk in resp.iter_content(chunk_size=1 << 16):
                fh.write(chunk)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read a script aloud in an AudioPod voice.")
    parser.add_argument("script", nargs="?", type=Path, help="text file with the script")
    parser.add_argument("--text", help="the script itself, instead of a file")
    parser.add_argument("--voice", default="368", help="voice id (default 368)")
    parser.add_argument("--speed", type=float, default=1.0, help="0.25 to 4.0 (default 1.0)")
    parser.add_argument("--language", default="en", help="language code (default en)")
    parser.add_argument("--format", choices=["mp3", "wav", "ogg"], default="mp3")
    parser.add_argument("--out", type=Path, help="audio file (default: voiceover.<format>)")
    parser.add_argument("--timeout", type=int, default=600, help="seconds to wait for the job")
    args = parser.parse_args(argv)

    if (args.script is None) == (args.text is None):
        parser.error("give a script file or --text, not both")
    text = args.text if args.text is not None else args.script.read_text(encoding="utf-8")
    if not text.strip():
        parser.error("the script is empty")
    if len(text) > MAX_CHARS:
        parser.error(f"the script has {len(text):,} characters; split it into parts of {MAX_CHARS:,} or fewer")

    if not os.environ.get("AUDIOPOD_API_KEY"):
        sys.exit("Set AUDIOPOD_API_KEY. Create a key at https://go2.gg/ap-gh-keys")

    out = args.out or Path(f"voiceover.{args.format}")
    client = Client()
    print(f"Generating {len(text):,} characters of speech with voice {args.voice}...")
    job = client.voice.generate_speech(
        voice_id=args.voice,
        text=text,
        speed=args.speed,
        language=args.language,
        audio_format=args.format,
        wait_for_completion=True,
        timeout=args.timeout,
    )
    download(job["output_url"], out)
    print(f"Saved {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
