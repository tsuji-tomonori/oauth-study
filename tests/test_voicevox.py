"""ローカルの模擬 HTTP サーバーで API 連携を検査。音声モデルは使わない。"""

import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.parse
import wave
from contextlib import contextmanager
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from common import RATE, cached_audio, read_script
from voicevox import Engine


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, data):
        is_audio = isinstance(data, bytes)
        body = data if is_audio else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "audio/wav" if is_audio else "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/version":
            self.send("test")
        elif self.path == "/speakers":
            self.send([{"name": "四国めたん", "styles": [{"name": "ノーマル", "id": 91}]}])
        else:
            self.send_error(404)

    def do_POST(self):
        parts = urllib.parse.urlsplit(self.path)
        params = urllib.parse.parse_qs(parts.query)
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length)) if length else None
        self.server.requests.append((parts.path, params, data))
        if parts.path == "/audio_query":
            def mora(text):
                return dict(text=text, consonant_length=.04, vowel_length=.08, pitch=5.5)

            self.send({"kana": "コノタメニツカウシクミガ、ピクシイデス", "accent_phrases": [
                dict(moras=[mora(c) for c in "コノタメニツカウシクミガ"],
                     pause_mora=dict(consonant_length=None, vowel_length=.45)),
                dict(moras=[mora(c) for c in "ピクシイデス"], pause_mora=None),
            ], "speedScale": 1.0})
        elif parts.path == "/synthesis":
            audio = io.BytesIO()
            with wave.open(audio, "wb") as f:
                f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                f.writeframes(b"\x00\x06\x00\xfa" * 42_000)
            self.send(audio.getvalue())
        else:
            self.send_error(404)


@contextmanager
def server():
    with HTTPServer(("127.0.0.1", 0), Handler) as httpd:
        httpd.requests = []
        thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.02})
        thread.start()
        try:
            yield f"http://127.0.0.1:{httpd.server_port}", httpd.requests
        finally:
            httpd.shutdown()
            thread.join()


class VoiceTests(unittest.TestCase):
    def test_requests_and_cache(self):
        row = next(line for line in read_script() if "PKCE" in line.text)
        with tempfile.TemporaryDirectory() as tmp, server() as (url, calls):
            path = Path(tmp)
            engine = Engine(url)
            self.assertEqual(engine.style_id, 91)
            self.assertTrue(engine.generate(row, speed=0.98, build=path))
            self.assertEqual(calls[0][:2], ("/audio_query", {"text": [row.speech], "speaker": ["91"]}))
            self.assertEqual(calls[1][:2], ("/synthesis", {"speaker": ["91"]}))
            self.assertEqual(calls[1][2]["speedScale"], 0.98)
            self.assertEqual(calls[1][2]["outputSamplingRate"], RATE)
            self.assertFalse(calls[1][2]["outputStereo"])
            first, last = calls[1][2]["accent_phrases"]
            self.assertAlmostEqual(first["pause_mora"]["vowel_length"],
                                   (row.delivery[0].pause_ms - 40) / 1000)
            self.assertGreater(last["moras"][0]["pitch"], last["moras"][-1]["pitch"])
            info = {}
            self.assertEqual(len(cached_audio(row, path, metadata=info)), 84_000 * 2)
            self.assertEqual(len(info["phrases"]), len(row.delivery))
            self.assertLess(info["phrases"][0][1], info["phrases"][1][0])
            self.assertIn("ピクシイ", info["kana"])
            self.assertFalse(engine.generate(row, speed=0.98, build=path))
            self.assertEqual(len(calls), 2)
            # 音声だけが残っていても図を切り替える時刻がなければ再生成する。
            del info["phrases"]
            (path / "voice" / (row.key + ".json")).write_text(json.dumps(info), encoding="utf-8")
            self.assertTrue(engine.generate(row, speed=0.98, build=path))
            self.assertTrue(engine.generate(row, speed=1.0, build=path))
            self.assertTrue(engine.generate(row, force=True, build=path))
            self.assertIsNone(cached_audio(replace(row, speech="変更後"), path))
            revised = row.delivery[0]._replace(pause_ms=600)
            self.assertIsNone(cached_audio(replace(row, delivery=(revised, *row.delivery[1:])), path))
            (path / "voice" / (row.key + ".wav")).write_bytes(b"broken")
            self.assertTrue(engine.generate(row, build=path))


if __name__ == "__main__":
    unittest.main()
