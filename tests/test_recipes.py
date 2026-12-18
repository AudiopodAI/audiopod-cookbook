import pytest


@pytest.fixture
def audio(tmp_path):
    path = tmp_path / "interview.mp3"
    path.write_bytes(b"fake audio")
    return path


def test_split_speakers(load, client, downloads, audio, tmp_path):
    client.speaker.extract.return_value = {
        "status": "COMPLETED",
        "result": {
            "speakers": [
                {"label": "SPEAKER_0", "download_url": "https://cdn.example/a/SPEAKER_0.wav?sig=1"},
                {"label": "SPEAKER_1", "download_url": "https://cdn.example/a/SPEAKER_1.wav?sig=1"},
            ]
        },
    }
    out = tmp_path / "out"

    assert load("split-speakers").main([str(audio), "--speakers", "2", "--overlap", "separate", "--out", str(out)]) == 0

    client.speaker.extract.assert_called_once_with(
        audio_file=str(audio),
        num_speakers=2,
        min_speakers=None,
        max_speakers=None,
        overlap_mode="separate",
        wait_for_completion=True,
        timeout=1800,
    )
    assert [dest.name for _, dest in downloads] == ["SPEAKER_0.wav", "SPEAKER_1.wav"]


def test_split_speakers_from_url(load, client, tmp_path):
    client.speaker.extract.return_value = {"result": {"speakers": []}}

    load("split-speakers").main(["https://example.com/panel.mp3", "--min-speakers", "2", "--max-speakers", "4", "--out", str(tmp_path)])

    kwargs = client.speaker.extract.call_args.kwargs
    assert kwargs["url"] == "https://example.com/panel.mp3"
    assert "audio_file" not in kwargs
    assert (kwargs["min_speakers"], kwargs["max_speakers"]) == (2, 4)


def test_karaoke(load, client, downloads, audio, tmp_path):
    client.stem_extraction.separate.return_value = {
        "status": "COMPLETED",
        "download_urls": {
            "vocals": "https://cdn.example/j/vocals.wav",
            "instrumental": "https://cdn.example/j/instrumental.wav",
        },
    }

    assert load("karaoke").main([str(audio), "--out", str(tmp_path / "k")]) == 0

    client.stem_extraction.separate.assert_called_once_with(
        file=str(audio), mode="two", wait_for_completion=True, timeout=900
    )
    assert sorted(dest.name for _, dest in downloads) == ["instrumental.wav", "vocals.wav"]


def test_subtitles(load, client, audio, tmp_path):
    client.transcription.transcribe.return_value = {"id": 42, "status": "COMPLETED"}
    client.transcription.get_transcript.return_value = "1\n00:00:00,000 --> 00:00:02,000\nHello\n"
    out = tmp_path / "talk.srt"

    assert load("subtitles").main([str(audio), "--speakers", "--language", "en", "--out", str(out)]) == 0

    client.transcription.transcribe.assert_called_once_with(
        audio_file=str(audio),
        language="en",
        speaker_diarization=True,
        wait_for_completion=True,
        timeout=900,
    )
    client.transcription.get_transcript.assert_called_once_with(42, format="srt")
    assert out.read_text().endswith("Hello\n")


def test_subtitles_default_name(load, client, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    client.transcription.transcribe.return_value = {"id": 7}
    client.transcription.get_transcript.return_value = "WEBVTT\n"

    load("subtitles").main(["https://example.com/shows/episode-12.mp3", "--format", "vtt"])

    assert client.transcription.transcribe.call_args.kwargs["url"] == "https://example.com/shows/episode-12.mp3"
    assert (tmp_path / "episode-12.vtt").read_text() == "WEBVTT\n"


def test_voiceover(load, client, downloads, tmp_path):
    script = tmp_path / "script.txt"
    script.write_text("Welcome to the show.")
    client.voice.generate_speech.return_value = {"status": "completed", "output_url": "https://cdn.example/t/1.wav"}
    out = tmp_path / "vo.wav"

    assert load("voiceover").main([str(script), "--voice", "368", "--format", "wav", "--speed", "1.1", "--out", str(out)]) == 0

    client.voice.generate_speech.assert_called_once_with(
        voice_id="368",
        text="Welcome to the show.",
        speed=1.1,
        language="en",
        audio_format="wav",
        wait_for_completion=True,
        timeout=600,
    )
    assert downloads == [("https://cdn.example/t/1.wav", out)]


def test_voiceover_rejects_long_scripts(load, client):
    with pytest.raises(SystemExit):
        load("voiceover").main(["--text", "a" * 20_001])
    client.voice.generate_speech.assert_not_called()


def test_batch_transcribe(load, client, tmp_path):
    folder = tmp_path / "recordings"
    folder.mkdir()
    for name in ("a.mp3", "b.wav", "c.mp4", "notes.txt"):
        (folder / name).write_bytes(b"x")
    out = folder / "transcripts"
    out.mkdir()
    (out / "c.txt").write_text("done earlier")

    client.transcription.transcribe.side_effect = [{"job_id": 1}, {"job_id": 2}]
    client.transcription.wait_for_completion.side_effect = [{"id": 1}, Exception("Transcription failed: bad file")]
    client.transcription.get_transcript.return_value = "hello"

    assert load("batch-transcribe").main([str(folder)]) == 1

    assert [c.kwargs["audio_file"] for c in client.transcription.transcribe.call_args_list] == [
        str(folder / "a.mp3"),
        str(folder / "b.wav"),
    ]
    assert client.transcription.transcribe.call_args.kwargs["speaker_diarization"] is False
    assert [c.args[0] for c in client.transcription.wait_for_completion.call_args_list] == [1, 2]
    client.transcription.get_transcript.assert_called_once_with(1, format="txt")
    assert (out / "a.txt").read_text() == "hello"
    assert not (out / "b.txt").exists()
    assert (out / "c.txt").read_text() == "done earlier"


def test_batch_transcribe_json(load, client, tmp_path):
    (tmp_path / "a.m4a").write_bytes(b"x")
    client.transcription.transcribe.return_value = {"job_id": 5}
    client.transcription.get_transcript.return_value = {"segments": [{"text": "hi"}]}

    assert load("batch-transcribe").main([str(tmp_path), "--format", "json", "--out", str(tmp_path / "t")]) == 0

    client.transcription.get_transcript.assert_called_once_with(5, format="json")
    assert '"hi"' in (tmp_path / "t" / "a.json").read_text()


def test_clean_up_audio(load, client, downloads, tmp_path):
    video = tmp_path / "interview.mp4"
    video.write_bytes(b"x")
    client.denoiser.denoise.return_value = {
        "status": "COMPLETED",
        "output_url": "https://cdn.example/d/out.wav",
        "video_output_url": "https://cdn.example/d/out.mp4",
    }

    assert load("clean-up-audio").main([str(video), "--mode", "ultra", "--out", str(tmp_path / "o")]) == 0

    client.denoiser.denoise.assert_called_once_with(
        file=str(video), mode="ultra", wait_for_completion=True, timeout=900
    )
    assert [dest.name for _, dest in downloads] == ["interview_clean.wav", "interview_clean_video.mp4"]


@pytest.mark.parametrize(
    "slug, argv",
    [
        ("split-speakers", ["x.mp3"]),
        ("karaoke", ["x.mp3"]),
        ("subtitles", ["x.mp3"]),
        ("voiceover", ["--text", "hi"]),
        ("batch-transcribe", ["."]),
        ("clean-up-audio", ["x.mp3"]),
    ],
)
def test_missing_key_exits(load, monkeypatch, slug, argv):
    module = load(slug)
    monkeypatch.delenv("AUDIOPOD_API_KEY")
    with pytest.raises(SystemExit, match="AUDIOPOD_API_KEY"):
        module.main(argv)
