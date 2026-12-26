"""台本と絵コンテの読み込み。Python 標準ライブラリだけを利用する。"""

import argparse
import hashlib
import json
import re
import wave
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

if __package__:
    from .narrators import VOICE, SHORT
else:
    from narrators import VOICE, SHORT

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
SOURCE = ROOT / "script"
RATE = 24_000
FPS = 24
SAMPLES_PER_FRAME = RATE // FPS
SPEAKER = "四国めたん"
STYLE = "ノーマル"
CREDIT = SHORT[VOICE]


@dataclass(frozen=True)
class Line:
    key: str
    chapter: int
    title: str
    number: int
    count: int
    text: str
    speech: str
    shots: list

    @property
    def digest(self):
        data = [self.speech, SPEAKER, STYLE, RATE] if VOICE == "metan" else [self.speech, VOICE, RATE, "v2"]
        return hashlib.sha256(json.dumps(data).encode()).hexdigest()


def read_script(source=SOURCE):
    board = json.loads((source / "storyboard.json").read_text(encoding="utf-8"))
    words = json.loads((source / "readings.json").read_text(encoding="utf-8"))
    pattern = re.compile("|".join(map(re.escape, sorted(words, key=len, reverse=True))))
    lines, keys = [], set()
    chapter = 0
    number = 0
    raw = (source / "narration.txt").read_text(encoding="utf-8-sig")
    for n, row in enumerate(raw.splitlines(), 1):
        if not row.strip():
            continue
        if header := re.fullmatch(r"# (\d{2}) (.+)", row):
            if int(header[1]) != chapter + 1 or (chapter and not number):
                raise ValueError(f"台本 {n} 行目の章番号または前章の本文を確認してください")
            chapter, title, number = int(header[1]), header[2], 0
            continue
        key, _, text = row.partition(" ")
        number += 1
        if not chapter or key != f"{chapter:02}-{number:02}" or not text.strip():
            raise ValueError(f"台本 {n} 行目の ID または本文が不正です")
        if not board.get(key) or not all(isinstance(op, list) and op for op in board[key]):
            raise ValueError(f"{key} の絵コンテを確認してください")
        keys.add(key)
        speech = pattern.sub(lambda m: words[m[0]], text)
        speech = re.sub(r'[\s「」]', "", speech)
        if VOICE != "metan":
            # Separating every digit can merge the adjacent fives or add
            # long pauses. These spellings were auditioned for each voice.
            ed = ("デンシ署名の一例として、エドニーゴーゴーイチキュー"
                  if VOICE == "pocket" else "電子署名の一例として、エドにーごーごーいちきゅう")
            speech = speech.replace("電子署名の一例として、エド、に、ご、ご、いち、きゅう", ed)
            speech = speech.replace("エス、に、ご、ろく", "エスニーゴーロク")
            speech = speech.replace("いってんさん", "イッテンサン")
            if chapter in (9, 13):
                speech = speech.replace("印", "しるし")
        lines.append((key, chapter, title, number, text, speech))
    if chapter != 16 or not number or keys != set(board):
        raise ValueError(f"台本と全16章の絵コンテが一致しません。差分 {keys ^ set(board)}")
    counts = Counter(row[1] for row in lines)
    return [Line(key, ch, title, i, counts[ch], text, spoken, board[key])
            for key, ch, title, i, text, spoken in lines]


def selection(parser: argparse.ArgumentParser):
    parser.add_argument("--chapter", type=int, choices=range(1, 17), metavar="N",
                        help="章番号を指定。省略時は全章")
    parser.add_argument("--limit", type=int, metavar="N", help="選択範囲の先頭 N 件だけ処理")


def select(args):
    lines = [row for row in read_script() if not args.chapter or row.chapter == args.chapter]
    if args.limit is not None and args.limit < 1:
        raise ValueError("--limit には 1 以上を指定してください")
    return lines[:args.limit]


def read_pcm(source):
    """未対応形式、空の音声、途中で切れた WAV を検出する。"""
    with wave.open(str(source) if isinstance(source, Path) else source, "rb") as f:
        if (f.getnchannels(), f.getsampwidth(), f.getframerate()) != (1, 2, RATE):
            raise ValueError(f"WAV はモノラル、16 bit、{RATE} Hz が必要です")
        size = f.getnframes()
        data = f.readframes(size)
        if size < 1 or len(data) != 2 * size:
            raise ValueError("WAV が空か、途中で切れています")
        return data


def cached_audio(line, build=BUILD, wanted=None):
    path = build / "voice" / line.key
    try:
        info = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        if info["digest"] != line.digest or (wanted and info != wanted):
            return None
        return read_pcm(path.with_suffix(".wav"))
    except (ValueError, KeyError, TypeError, OSError, EOFError, wave.Error):
        return None
