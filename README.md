# AudioPod Cookbook

Copy-paste Python recipes for the [AudioPod](https://go2.gg/ap-gh-home) API. Each
recipe is one short script that does a real job end to end: it uploads your file
(or sends a URL), waits for the job, and saves the results next to you.

| Recipe | What it does |
|---|---|
| [`split-speakers`](#split-a-podcast-into-one-file-per-speaker) | One audio file per speaker from a podcast, interview or call |
| [`karaoke`](#make-a-karaoke-track) | An instrumental (karaoke) track and an acapella from a song |
| [`subtitles`](#turn-a-recording-into-srt-subtitles) | SRT or VTT subtitles from an audio or video file |
| [`voiceover`](#voice-over-a-script) | A voiceover of your script with text to speech |
| [`batch-transcribe`](#batch-transcribe-a-folder) | Transcripts for every recording in a folder |
| [`clean-up-audio`](#clean-up-a-noisy-recording) | A copy of a noisy recording with the background noise removed |

## Setup

You need Python 3.8 or later and an AudioPod API key.

```bash
git clone https://github.com/AudiopodAI/audiopod-cookbook.git
cd audiopod-cookbook
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export AUDIOPOD_API_KEY="ap_..."
```

Create a key on the [API keys page](https://go2.gg/ap-gh-keys). The free plan
includes 1,000 credits a month with no card. Paid plans start at $20 a month, or
pay as you go from $5 with no subscription. See [pricing](https://go2.gg/ap-gh-pricing).

Every recipe takes a local file or a URL of one, and `--help` lists its options.
Download links in the API's responses are short-lived, so the recipes save the
files as soon as a job finishes.

## Split a podcast into one file per speaker

```bash
python recipes/split-speakers/main.py interview.mp3 --speakers 2
```

Saves `speakers/SPEAKER_0.wav`, `speakers/SPEAKER_1.wav` and so on, one per
person. It calls `client.speaker.extract()`.

- `--speakers N` sets the exact count. Leave it out to detect it, or give a range
  with `--min-speakers` and `--max-speakers`. If two people sound alike, set the
  exact count.
- `--overlap` decides what happens when people talk at once: `separate` isolates
  each voice, `duplicate` keeps the overlap in every track it belongs to,
  `exclusive` keeps it only in the main speaker's track.
- Only need to know who said what? `subtitles --speakers` costs less.

## Make a karaoke track

```bash
python recipes/karaoke/main.py song.mp3
```

Splits the song into two stems and saves both in `karaoke/`: `instrumental`
(the karaoke track) and `vocals` (the acapella). It calls
`client.stem_extraction.separate(mode="two")`, which every plan includes.

For more stems (drums, bass, guitar, piano), change `mode` to `"four"` or `"six"`.
See the [docs](https://go2.gg/ap-gh-docs) for every mode.

## Turn a recording into SRT subtitles

```bash
python recipes/subtitles/main.py talk.mp4
python recipes/subtitles/main.py https://example.com/episode.mp3 --format vtt --speakers
```

Transcribes the recording with AudioTranscribe and writes `talk.srt` (or `.vtt`).
It calls `client.transcription.transcribe()`, then
`client.transcription.get_transcript(job_id, format="srt")`.

- `--speakers` labels who is speaking.
- `--language en` sets the language. It is detected if you leave it out.

## Voice over a script

```bash
python recipes/voiceover/main.py script.txt --voice 368
python recipes/voiceover/main.py --text "Welcome to the show." --format wav
```

Reads the script aloud and saves `voiceover.mp3`. It calls
`client.voice.generate_speech()`.

- `--voice` takes a voice id. Browse and preview voices in the
  [voice library](https://go2.gg/ap-cb-voices), or list the ones your key can use
  with `client.voice.list_voices()`. A voice you cloned works too.
- `--speed` runs from 0.25 to 4.0. `--format` is `mp3`, `wav` or `ogg`.
- One request takes up to 20,000 characters. Split longer scripts into parts.
- Direct the delivery inline in your script, for example `[warm, unhurried]` at
  the start of a line or `<break time="600ms"/>` for a pause.

## Batch-transcribe a folder

```bash
python recipes/batch-transcribe/main.py recordings/
python recipes/batch-transcribe/main.py recordings/ --format srt --speakers
```

Submits every audio and video file in the folder, then saves one transcript per
file in `recordings/transcripts/` as each finishes. It calls
`client.transcription.transcribe()` for each file, then
`client.transcription.wait_for_completion()` and `get_transcript()`.

- `--format` is `txt`, `srt`, `vtt` or `json`.
- Files that already have a transcript are skipped, so rerunning after an
  interruption picks up where it left off.
- A file that fails is reported and the rest still finish. The script then exits
  with status 1.

## Clean up a noisy recording

```bash
python recipes/clean-up-audio/main.py voice-memo.m4a
python recipes/clean-up-audio/main.py interview.mp4 --mode ultra
```

Removes hiss, hum, wind and room noise and saves `voice-memo_clean.<ext>`. For a
video you also get `interview_clean_video.mp4`, the video with the cleaned audio.
It calls `client.denoiser.denoise()`.

- `--mode` is `balanced` (fastest), `studio` (the default, broadcast and podcast
  quality) or `ultra` (highest fidelity).
- Music in the background is not noise. To pull a voice out of a song, use the
  karaoke recipe.

## Tests

The tests mock the AudioPod client, so they need no key and make no API calls.
The mocks are built from the SDK's own classes, so a recipe that calls a method
or argument the SDK does not have fails the test.

```bash
pip install -r requirements-dev.txt
pytest
```

## More

- [AudioPod docs](https://go2.gg/ap-gh-docs) and the
  [Python SDK reference](https://go2.gg/ap-gh-py-docs)
- [Use AudioPod from AI agents](https://go2.gg/ap-gh-agents)

## License

[MIT](LICENSE)
