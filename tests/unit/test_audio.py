import wave

import pytest

from src.audio.__main__ import analyze_wav


def test_silent_wav_metrics(tmp_path):
    path = tmp_path / 'silent.wav'
    with wave.open(str(path),'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(8000)
        out.writeframes(b'\x00\x00' * 8000)
    report = analyze_wav(path)
    assert report['duration_seconds'] == 1
    assert report['low_energy_fraction'] == 1
    assert report['longest_low_energy_seconds'] == 1
