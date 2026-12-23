"""MP4 の映像、音声、章位置、字幕を制作タイムラインと照合する。"""

import argparse
import json
import subprocess
import sys
from fractions import Fraction
from itertools import groupby
from pathlib import Path

from build import timestamp


def verify(timeline, media, subtitles):
    cuts = timeline["cuts"]
    fps, frames = timeline["fps"], timeline["frames"]
    video = next((s for s in media["streams"] if s["codec_type"] == "video"), {})
    audio = next((s for s in media["streams"] if s["codec_type"] == "audio"), {})
    if video.get("codec_name") != "h264" or audio.get("codec_name") != "aac":
        raise ValueError("H.264 映像または AAC 音声がありません")
    if (video["width"], video["height"]) != (1280, 720) or Fraction(video["r_frame_rate"]) != fps:
        raise ValueError("解像度またはフレームレートが異なります")
    if int(video["nb_frames"]) != frames:
        raise ValueError("総フレーム数が一致しません")
    for track in [video, audio]:
        if abs(float(track["duration"]) - frames / fps) >= 1 / fps:
            raise ValueError(f"{track['codec_type']} の再生時間に 1 フレーム以上の差があります")
    actual = media["chapters"]
    expected = [list(group) for _, group in groupby(cuts, key=lambda cut: cut["chapter"])]
    if len(actual) != len(expected):
        raise ValueError("章数が一致しません")
    for ch, group in zip(actual, expected):
        start = group[0]["start"] / fps
        end = (group[-1]["start"] + group[-1]["frames"]) / fps
        if (ch["tags"]["title"] != group[0]["title"]
                or abs(float(ch["start_time"]) - start) > 0.002
                or abs(float(ch["end_time"]) - end) > 0.002):
            raise ValueError(f"章の位置またはタイトルが異なります。{group[0]['title']}")
    lines = []
    for i, (_, group) in enumerate(groupby(cuts, key=lambda cut: cut["id"]), 1):
        shots = list(group)
        start = timestamp(shots[0]["start"])
        end = timestamp(shots[-1]["start"] + shots[-1]["frames"])
        lines.append(f"{i}\n{start} --> {end}\n{shots[0]['text']}")
    if subtitles.strip() != "\n\n".join(lines):
        raise ValueError("字幕の開始位置、終了位置または本文が一致しません")
    print(f"検査完了  {len(actual)} 章 / {len(lines)} 文 / {frames} フレーム / {timestamp(frames)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    media = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_chapters", "-of", "json", str(args.video)
    ])
    data = json.loads((args.folder / "timeline.json").read_text(encoding="utf-8"))
    verify(data, json.loads(media), (args.folder / "subtitles.srt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as exc:
        sys.exit(f"動画の検査に失敗しました。{exc}")
