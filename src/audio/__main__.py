"""Optional PCM WAV signal metrics; no speech recognition or emotional inference."""

import argparse
from array import array
import json
import math
import sys
import wave


def analyze_wav(path, silence_db=-40):
    with wave.open(str(path), "rb") as source:
        channels, width, rate = source.getnchannels(), source.getsampwidth(), source.getframerate()
        if width != 2 or channels not in (1, 2) or source.getcomptype() != "NONE":
            raise ValueError("audio analysis requires uncompressed 16-bit mono/stereo PCM WAV")
        if source.getnframes() / rate > 1800:
            raise ValueError("audio exceeds 30 minute limit")
        frame_size = max(1, rate // 50)
        total_frames = silent_frames = run = longest = 0
        clipped = samples_seen = 0
        while data := source.readframes(frame_size):
            samples = array("h", data)
            if sys.byteorder != "little":
                samples.byteswap()
            count = len(samples) // channels
            total_frames += count
            samples_seen += len(samples)
            clipped += sum(abs(sample) >= 32760 for sample in samples)
            rms = math.sqrt(sum(sample * sample for sample in samples) / len(samples)) / 32768
            db = 20 * math.log10(rms) if rms else -120
            if db < silence_db:
                silent_frames += count
                run += count
                longest = max(longest, run)
            else:
                run = 0
        if not total_frames:
            raise ValueError("empty audio")
        return {"duration_seconds": total_frames / rate, "sample_rate": rate, "channels": channels,
                "silence_threshold_dbfs": silence_db, "low_energy_fraction": silent_frames / total_frames,
                "longest_low_energy_seconds": longest / rate,
                "clipped_sample_fraction": clipped / samples_seen,
                "limitations": "Energy heuristic only; quiet speech and noise can be misclassified. No ASR, diarization, emotion, or policy verdict."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    args = parser.parse_args()
    try:
        print(json.dumps(analyze_wav(args.input), indent=2))
    except (ValueError, OSError, wave.Error) as exc:
        parser.exit(2, f"Audio input error: {exc}\n")
