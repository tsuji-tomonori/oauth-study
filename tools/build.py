"""音声の実測時間から字幕、チャプター、映像を組み立てる。"""

import argparse
import json
import os
import subprocess
import sys
import wave

from common import (BUILD, CREDIT, FPS, RATE, ROOT, SAMPLES_PER_FRAME,
                    cached_audio, select, selection)


def timestamp(frame):
    total_ms = round(frame * 1000 / FPS)
    minutes, ms = divmod(total_ms, 60_000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{ms // 1000:02},{ms % 1000:03}"


def shot_starts(row, active, metadata):
    """指定した句間に次の図を出す。長い間では直前の図を読む時間を残す。"""
    n = len(row.shots)
    if not row.cut_after or not metadata:
        return [active * j // n for j in range(n)]
    phrases = metadata.get("phrases", [])
    if len(phrases) != len(row.delivery):
        raise ValueError(f"{row.key} の句の時刻がありません。音声を再合成してください")
    starts = [0]
    for i in row.cut_after:
        left, right = phrases[i][1], phrases[i + 1][0]
        if not 0 < left < right < active * SAMPLES_PER_FRAME:
            raise ValueError(f"{row.key} の句間の時刻が不正です")
        at = right - min((right - left) // 2, RATE // 5)
        # 倍速でも各カットを最低 12 フレーム確保する。
        frame = round(at / SAMPLES_PER_FRAME)
        starts.append(min(active - (n - len(starts)) * 12, max(starts[-1] + 12, frame)))
    return starts


def plan(lines, out, *, preview=False, build=BUILD):
    out.mkdir(parents=True, exist_ok=True)
    cuts, subtitles, chapters = [], [], []
    pos = 0
    # 24 kHz、24 fps なので 1 フレームは常に 1,000 サンプル。
    # 各文をフレーム境界まで無音で補い、映像と音声のずれを累積させない。
    wav = None
    if not preview:
        wav = wave.open(str(out / "narration.tmp"), "wb")
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
    try:
        for i, row in enumerate(lines):
            if i == 0 or lines[i - 1].chapter != row.chapter:
                chapters.append({"title": row.title, "start": pos})
            last = i == len(lines) - 1
            boundary = last or row.chapter != lines[i + 1].chapter
            info = {}
            if preview:
                spoken = max(72, len(row.text) * 4)
            else:
                pcm = cached_audio(row, build, metadata=info) if row.cut_after else cached_audio(row, build)
                if pcm is None:
                    raise ValueError(f"{row.key} の音声が未生成、変更済み、または不正です。"
                                     "python tools/voicevox.py を実行してください")
                samples = len(pcm) // 2
                spoken = (samples + SAMPLES_PER_FRAME - 1) // SAMPLES_PER_FRAME
            n = len(row.shots)
            active = max(spoken, n * 12)
            pause = 24 if last else 14 if boundary else 3
            frames = active + pause
            if wav:
                wav.writeframesraw(pcm)
                wav.writeframesraw(bytes(2 * (frames * SAMPLES_PER_FRAME - samples)))
            starts = shot_starts(row, active, info)
            for start, end, op in zip(starts, starts[1:] + [frames], row.shots, strict=True):
                cuts.append(dict(id=row.key, chapter=row.chapter, title=row.title,
                                 number=row.number, count=row.count, text=row.text,
                                 start=pos + start, frames=end - start, op=op,
                                 credit=CREDIT if i == 0 or last else None))
            subtitles.append(f"{i+1}\n{timestamp(pos)} --> {timestamp(pos+frames)}\n{row.text}\n\n")
            pos += frames
            chapters[-1]["end"] = pos
    finally:
        if wav:
            wav.close()
    if not preview:
        (out / "narration.tmp").replace(out / "narration.wav")
    (out / "subtitles.srt").write_text("".join(subtitles), encoding="utf-8")
    metadata = [";FFMETADATA1", "title=パン屋で学ぶ OAuth 2.0", "comment=" + CREDIT]
    for chapter in chapters:
        title = "".join(("\\" if ch in "\\;#=" else "") + ch for ch in chapter["title"])
        metadata.extend(["[CHAPTER]", f"TIMEBASE=1/{FPS}", f"START={chapter['start']}",
                         f"END={chapter['end']}", "title=" + title])
    (out / "chapters.txt").write_text("\n".join(metadata) + "\n", encoding="utf-8")
    data = {"frames": pos, "fps": FPS, "cuts": cuts}
    (out / "timeline.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def render(out, mode):
    renderer = ["node", "--expose-gc", str(ROOT / "src/render.cjs"),
                str(out / "timeline.json"), mode]
    if mode != "video":
        subprocess.run(renderer, check=True)
        return
    dest = ROOT / "dist"
    dest.mkdir(parents=True, exist_ok=True)
    name = "oauth-study" if out.name == "all" else "oauth-study-" + out.name
    tmp = dest / (name + ".part.mp4")
    target = dest / (name + ".mp4")
    args = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-nostdin", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1280x720", "-framerate", str(FPS),
        "-i", "pipe:0", "-i", str(out / "narration.wav"),
        "-f", "ffmetadata", "-i", str(out / "chapters.txt"),
        "-map", "0:v:0", "-map", "1:a:0", "-map_chapters", "2", "-map_metadata", "2",
        "-metadata:s:a:0", "language=jpn", "-metadata:s:v:0", "language=jpn",
        "-c:v", "libx264", "-preset", "veryfast", "-tune", "animation",
        "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000",
        "-b:a", "128k", "-movflags", "+faststart", str(tmp),
    ]
    with subprocess.Popen(renderer, stdout=subprocess.PIPE) as node:
        try:
            subprocess.run(args, stdin=node.stdout, check=True)
        finally:
            node.stdout.close()
            if node.poll() is None and sys.exc_info()[0] is not None:
                node.terminate()
        if node.wait() != 0:
            raise RuntimeError("映像の描画が完了しませんでした")
    os.replace(tmp, target)
    print(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection(parser)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="音声なしで全カットを検査")
    group.add_argument("--preview", action="store_true", help="音声なしで確認用の画像を生成")
    group.add_argument("--audio-only", action="store_true", help="結合した音声、字幕、タイムラインのみ出力")
    args = parser.parse_args()
    lines = select(args)
    name = f"ch{args.chapter:02}" if args.chapter else "all"
    if args.limit:
        name += f"-first{args.limit}"
    mode = "check" if args.check else "preview" if args.preview else "video"
    out = BUILD / mode / name if mode != "video" else BUILD / name
    data = plan(lines, out, preview=mode != "video")
    print(f"{len(lines)} 文 / {len(data['cuts'])} カット   {out}", flush=True)
    if mode == "video":
        print(f"長さ {timestamp(data['frames'])}", flush=True)
    if not args.audio_only:
        render(out, mode)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError, wave.Error) as exc:
        sys.exit(f"制作を中断しました。{exc}")
