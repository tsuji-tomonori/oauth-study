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
            self.send({"accent_phrases": [], "speedScale": 1.0})
        elif parts.path == "/synthesis":
            audio = io.BytesIO()
            with wave.open(audio, "wb") as f:
                f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                f.writeframes(bytes(2 * 12_089))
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
            self.assertIn("accent_phrases", calls[1][2])
            self.assertEqual(len(cached_audio(row, path)), 12_089 * 2)
            self.assertFalse(engine.generate(row, speed=0.98, build=path))
            self.assertEqual(len(calls), 2)
            self.assertTrue(engine.generate(row, speed=1.0, build=path))
            self.assertTrue(engine.generate(row, force=True, build=path))
            self.assertIsNone(cached_audio(replace(row, speech="変更後"), path))
            (path / "voice" / (row.key + ".wav")).write_bytes(b"broken")
            self.assertTrue(engine.generate(row, build=path))


if __name__ == "__main__":
    unittest.main()
