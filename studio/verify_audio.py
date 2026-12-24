"""Compare decoded AAC with the original mono narration, chapter by chapter."""
import subprocess
import sys
from pathlib import Path

import numpy as np

from finish import timeline, verify


def decode(path, channels):
    return subprocess.Popen([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path),
        "-map", "0:a:0", "-ar", "48000", "-ac", str(channels), "-f", "f32le", "-"
    ], stdout=subprocess.PIPE)


def inspect(video, source, rows):
    verify(video, rows, True)
    verify(source, rows)
    marks = [(k[:2], r["i"]) for k, r in rows.items() if k.endswith("-01")]
    ends = [i for _, i in marks[1:]] + [list(rows.values())[-1]["j"]]
    errors = []
    with decode(video, 2) as mix, decode(source, 1) as voice:
        for (chapter, start), end in zip(marks, ends):
            samples = (end-start) * 2000
            speech = np.frombuffer(voice.stdout.read(samples*4), "<f4") * 10**(3/20)
            stereo = np.frombuffer(mix.stdout.read(samples*8), "<f4").reshape(-1, 2)
            length = min(len(stereo), len(speech))
            if length < samples - 2000:
                raise ValueError("音声の長さが不足しています")
            # AAC 残差を含むため、BGM と付随音のレベルは概算値。
            residual = stereo[:length] - speech[:length, None]
            db = 10 * np.log10((np.mean(speech**2) + 1e-12) /
                               (np.mean(residual**2) + 1e-12))
            peak = np.max(np.abs(stereo))
            print(f"第{chapter}章  ナレーションと背景音の差 {db:.1f} dB  最大振幅 {peak:.3f}")
            if not (8 < db < 32 and 0.01 < peak < 1):
                errors.append(chapter)
        for proc in (mix, voice):
            proc.stdout.read()
            if proc.wait():
                raise ValueError("音声を復号できませんでした")
    if errors:
        raise ValueError(f"音量または伴奏を確認してください {errors}")


if __name__ == "__main__":
    inspect(sys.argv[1], sys.argv[2], timeline(Path(sys.argv[3])))
