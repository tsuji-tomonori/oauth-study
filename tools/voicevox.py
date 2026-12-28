"""VOICEVOX Engine で四国めたん（ノーマル）のナレーションを合成する。"""

import argparse
import io
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path

from common import BUILD, RATE, SPEAKER, STYLE, cached_audio, read_pcm, select, selection
from metan import balance, direct


class Engine:
    def __init__(self, url):
        self.url = url.rstrip("/")
        self.version = self.request("version")
        speakers = self.request("speakers")
        self.style_id = next((
            style["id"] for speaker in speakers if speaker["name"] == SPEAKER
            for style in speaker["styles"] if style["name"] == STYLE
        ), None)
        if self.style_id is None:
            raise ValueError(f"{SPEAKER}（{STYLE}）が見つかりません。音声ライブラリを確認してください")

    def request(self, endpoint, query=None, body=None, *, wav=False):
        url = self.url + "/" + endpoint
        if query is not None:
            url += "?" + urllib.parse.urlencode(query)
        payload = None
        headers = {}
        if body is not None:
            payload = json.dumps(body, ensure_ascii=False).encode()
            headers["Content-Type"] = "application/json"
        method = "POST" if query is not None else "GET"
        req = urllib.request.Request(url, data=payload, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=180) as result:
                data = result.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:250]
            raise ValueError(f"/{endpoint} が HTTP {exc.code} を返しました。{detail}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise ValueError(f"{self.url} に接続できません。VOICEVOX の起動と URL を確認してください。{exc}") from exc
        return data if wav else json.loads(data)

    def generate(self, line, speed=1.0, force=False, build=BUILD):
        if not line.delivery:
            raise ValueError(f"{line.key} に四国めたんの演出がありません。OAUTH_VOICE を確認してください")
        # 文間には build.py の 3 フレームとフレーム丸め、前後の弱音も含まれる。
        gap = line.delivery[-1].pause_ms / 1000
        config = {
            "speedScale": speed, "outputSamplingRate": RATE, "outputStereo": False,
            "prePhonemeLength": .095, "postPhonemeLength": max(.12, gap - .29),
            "intonationScale": 1.20, "pitchScale": -.067,
        }
        meta = dict(digest=line.digest, speaker=SPEAKER, style=STYLE,
                    style_id=self.style_id, version=self.version, config=config)
        cached = {}
        if not force and cached_audio(line, build, meta, metadata=cached) is not None:
            phrases = cached.get("phrases")
            if isinstance(phrases, list) and len(phrases) == len(line.delivery) and cached.get("kana"):
                return False
        query = self.request("audio_query", {"text": line.speech, "speaker": self.style_id})
        query.update(config)
        timing = direct(query, line)
        audio = self.request("synthesis", {"speaker": self.style_id}, query, wav=True)
        pcm = balance(read_pcm(io.BytesIO(audio)), query, timing, line.delivery)
        meta["kana"] = query["kana"]
        meta["phrases"] = [[p.start, p.end] for p in timing]
        base = Path(build) / "voice" / line.key
        base.parent.mkdir(parents=True, exist_ok=True)
        # 合成失敗時は、既存のキャッシュや他の文の音声に触れない。
        tmp = base.with_suffix(".tmp")
        with wave.open(str(tmp), "wb") as f:
            f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            f.writeframes(pcm)
        tmp.replace(base.with_suffix(".wav"))
        tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(base.with_suffix(".json"))
        return True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    selection(p)
    p.add_argument("--url", default=os.getenv("VOICEVOX_URL", "http://127.0.0.1:50021"),
                   help="VOICEVOX Engine の URL")
    p.add_argument("--speed", default=1.0, type=float, help="句ごとに調整した話速への倍率。既定値は 1.0")
    p.add_argument("--force", action="store_true", help="選択した行を再合成")
    p.add_argument("--dry-run", action="store_true", help="通信せずに読みを表示")
    args = p.parse_args()
    if not 0.5 <= args.speed <= 2.0:
        p.error("--speed は 0.5 から 2.0 の範囲で指定してください")
    rows = select(args)
    if args.dry_run:
        for line in rows:
            print(line.key, line.speech)
        return
    engine = Engine(args.url)
    print(f"{SPEAKER}（{STYLE}）  style_id={engine.style_id}  engine={engine.version}")
    for i, line in enumerate(rows, 1):
        print(f"[{i}/{len(rows)}] {line.key}", end="  ", flush=True)
        created = engine.generate(line, args.speed, args.force)
        print("生成" if created else "既存音声を使用")
    print(f"保存先 {BUILD / 'voice'}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, EOFError, wave.Error, KeyError) as error:
        sys.exit(f"音声生成に失敗しました。{error}")
