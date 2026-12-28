"""強調字幕つきの映像に、元のナレーションだけを合わせる。"""

import argparse
import json
import subprocess
import wave
from pathlib import Path

from check_video import verify
from common import RATE, SAMPLES_PER_FRAME
from preview import loudness_filter


def narration_only(movie, folder, dest):
    timeline = json.loads((folder / "timeline.json").read_text(encoding="utf-8"))
    subtitles = (folder / "subtitles.srt").read_text(encoding="utf-8")
    media = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_chapters", "-of", "json", movie
    ])
    verify(timeline, json.loads(media), subtitles)
    voice = folder / "narration.wav"
    with wave.open(str(voice), "rb") as f:
        if (f.getframerate() != RATE or f.getnchannels() != 1 or
                f.getnframes() != timeline["frames"] * SAMPLES_PER_FRAME):
            raise ValueError("映像とナレーションの長さ、音声形式を確認してください")
    # loudnorm の末尾のブロックで時刻が飛ぶ場合も、サンプル数から連続した時刻を付ける。
    audio = f"{loudness_filter(voice)},aresample=48000,asetpts=N/SR/TB"
    # 音声とクレジットは BGM を加える前の素材から取る。映像は再圧縮しない。
    subprocess.run([
        "ffmpeg", "-v", "error", "-nostdin", "-n", "-i", movie, "-i", voice,
        "-f", "ffmetadata", "-i", folder / "chapters.txt",
        "-map", "0:v:0", "-map", "1:a:0", "-map_chapters", "2", "-map_metadata", "2",
        "-metadata:s:a:0", "language=jpn", "-metadata:s:v:0", "language=jpn",
        "-metadata:s:a:0", "handler_name=ナレーション",
        "-c:v", "copy", "-af", audio, "-c:a", "aac", "-ar", "48000",
        "-ac", "1", "-b:a", "160k", "-movflags", "+faststart", dest,
    ], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path, help="強調字幕入りの MP4")
    parser.add_argument("folder", type=Path, help="同じ動画の制作フォルダ（例 build/all）")
    parser.add_argument("dest", type=Path, help="新しい MP4 の保存先")
    args = parser.parse_args()
    narration_only(args.movie, args.folder, args.dest)
