"""Measure changes within shots, excluding captions and the chapter HUD."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np


def verify_motion(video, timeline):
    cuts = json.loads(Path(timeline).read_text(encoding="utf-8"))["cuts"]
    cmd = ["ffmpeg", "-v", "error", "-xerror", "-i", video, "-an", "-vf",
           "crop=1280:520:0:80,scale=160:65:flags=area", "-pix_fmt", "gray",
           "-f", "rawvideo", "-"]
    errors = []
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for cut in cuts:
            op = cut["op"]
            length = cut["frames"]
            data = proc.stdout.read(length * 160 * 65)
            if len(data) != length * 160 * 65:
                raise ValueError("映像が途中で終了しました " + cut["id"])
            if op[0] != "acting" and op[:2] not in (["displayPhone", "press1"],
                                                     ["displayPhone", "press2"]):
                continue
            x = np.frombuffer(data, dtype="uint8").reshape(length, -1).astype("int16")
            delta = np.abs(np.diff(x, axis=0)).mean(axis=1)
            moving = int((delta > .35).sum())
            print(cut["id"], op[1], moving, "frames, max", round(float(delta.max()), 2))
            # Even at maximum speed these gestures need an intermediate pose.
            if moving < 2 or (op[1] in {"mix", "sign", "press1", "press2"} and
                              moving < min(5, length // 4)):
                errors.append(cut["id"])
        if proc.stdout.read() or proc.wait():
            raise ValueError("映像の長さまたは復号を確認してください")
    if errors:
        raise ValueError(f"途中の動きが不足しています {errors}")


if __name__ == "__main__":
    verify_motion(*sys.argv[1:])
