import importlib.util
from pathlib import Path
from unittest.mock import MagicMock, create_autospec

import pytest
from audiopod.services import (
    DenoiserService,
    SpeakerService,
    StemExtractionService,
    TranscriptionService,
    VoiceService,
)

RECIPES = Path(__file__).resolve().parent.parent / "recipes"


@pytest.fixture
def client():
    # Autospec makes a call to a method or argument the SDK lacks fail the test.
    fake = MagicMock(name="Client")
    fake.speaker = create_autospec(SpeakerService, instance=True)
    fake.stem_extraction = create_autospec(StemExtractionService, instance=True)
    fake.transcription = create_autospec(TranscriptionService, instance=True)
    fake.voice = create_autospec(VoiceService, instance=True)
    fake.denoiser = create_autospec(DenoiserService, instance=True)
    return fake


@pytest.fixture
def downloads():
    return []


@pytest.fixture
def load(monkeypatch, client, downloads):
    monkeypatch.setenv("AUDIOPOD_API_KEY", "ap_test")

    def fake_download(url, dest):
        Path(dest).write_text(url)
        downloads.append((url, Path(dest)))

    def _load(slug):
        spec = importlib.util.spec_from_file_location(f"recipe_{slug.replace('-', '_')}", RECIPES / slug / "main.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        monkeypatch.setattr(module, "Client", lambda: client)
        if hasattr(module, "download"):
            monkeypatch.setattr(module, "download", fake_download)
        return module

    return _load
