from __future__ import annotations

import json
import wave
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_textgrid_phone_intervals_convert_to_merged_visemes(tmp_path):
    from app.character_studio.service import _textgrid_to_visemes

    grid = tmp_path / "sample.TextGrid"
    grid.write_text('''File type = "ooTextFile"\nObject class = "TextGrid"\n\nitem [1]:\n    class = "IntervalTier"\n    name = "phones"\n    intervals: size = 5\n    intervals [1]:\n        xmin = 0\n        xmax = 0.10\n        text = "a"\n    intervals [2]:\n        xmin = 0.10\n        xmax = 0.20\n        text = "ɑ"\n    intervals [3]:\n        xmin = 0.20\n        xmax = 0.28\n        text = "f"\n    intervals [4]:\n        xmin = 0.28\n        xmax = 0.38\n        text = "m"\n    intervals [5]:\n        xmin = 0.38\n        xmax = 0.50\n        text = "sil"\n''', encoding="utf-8")
    cues = _textgrid_to_visemes(grid, 500)
    assert [cue["viseme"] for cue in cues] == ["aa", "fv", "mbp", "rest"]
    assert cues[0]["duration_ms"] == 200  # adjacent open vowels were merged
    assert cues[-1]["at_ms"] == 380


def test_forced_alignment_adapter_invokes_mfa_and_persists_result(tmp_path, monkeypatch):
    import app.character_studio.service as service

    audio_root = tmp_path / "audio"
    audio_root.mkdir()
    monkeypatch.setattr(service, "AUDIO_DIR", audio_root)
    monkeypatch.setenv("COMPANION_MFA_DICTIONARY", "/models/dictionary.dict")
    monkeypatch.setenv("COMPANION_MFA_ACOUSTIC_MODEL", "/models/acoustic.zip")
    monkeypatch.setattr(service.shutil, "which", lambda _name: "/usr/bin/mfa")

    wav_path = tmp_path / "input.wav"
    with wave.open(str(wav_path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        output.writeframes(b"\x00\x00" * 8000)
    audio_bytes = wav_path.read_bytes()
    commands = []

    def fake_run(command, **kwargs):
        commands.append(command)
        textgrid = Path(command[6])
        textgrid.write_text('''File type = "ooTextFile"\nitem [1]:\n class = "IntervalTier"\n intervals [1]:\n  xmin = 0\n  xmax = 0.25\n  text = "h"\n intervals [2]:\n  xmin = 0.25\n  xmax = 0.50\n  text = "i"\n''', encoding="utf-8")
        return SimpleNamespace(stdout="", stderr="")

    monkeypatch.setattr(service.subprocess, "run", fake_run)
    result = service.forced_align_audio(audio_bytes, "hi there", "en")
    assert result["alignment_mode"] == "montreal-forced-aligner"
    assert [cue["viseme"] for cue in result["visemes"]] == ["rest", "ee"]
    assert len(commands) == 1 and commands[0][1] == "align_one"
    assert (audio_root / f"alignment_{result['alignment_id']}" / "result.json").is_file()


def test_forced_alignment_rejects_invalid_audio_and_missing_models(monkeypatch):
    import app.character_studio.service as service

    monkeypatch.setenv("COMPANION_MFA_DICTIONARY", "/models/dictionary.dict")
    monkeypatch.setenv("COMPANION_MFA_ACOUSTIC_MODEL", "/models/acoustic.zip")
    monkeypatch.setattr(service.shutil, "which", lambda _name: "/usr/bin/mfa")
    with pytest.raises(ValueError, match="valid PCM WAV"):
        service.forced_align_audio(b"not-a-wave", "hello")

    monkeypatch.setattr(service.shutil, "which", lambda _name: None)
    monkeypatch.delenv("COMPANION_MFA_DICTIONARY", raising=False)
    monkeypatch.delenv("COMPANION_MFA_ACOUSTIC_MODEL", raising=False)
    with pytest.raises(RuntimeError, match="requires MFA"):
        service.forced_align_audio(b"x", "hello")
