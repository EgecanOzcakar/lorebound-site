"""python3 tools/test_youtube_upload.py: runs login and upload against a fake Google on localhost."""
import json
import tempfile
import threading
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace

import youtube_upload as yt

seen = {}


class Google(BaseHTTPRequestHandler):
    channel = yt.CHANNEL

    def reply(self, body, **headers):
        self.send_response(200)
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def body(self):
        return self.rfile.read(int(self.headers["Content-Length"]))

    def do_GET(self):
        self.reply({"items": [{"id": self.channel, "snippet": {"title": "studio"}}]})

    def do_POST(self):
        data = self.body()
        if self.path == "/token":
            self.reply({"access_token": "access", "refresh_token": "refresh"})
        else:
            seen["meta"] = json.loads(data)
            self.reply({}, Location=f"{base}/put")

    def do_PUT(self):
        seen["clip"] = self.body()
        self.reply({"id": "abc", "status": seen["meta"]["status"]})

    def log_message(self, *args):
        pass


def refused(action, *args):
    try:
        action(*args)
    except SystemExit:
        return True
    return False


def browser(url):
    query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
    back = f"{query['redirect_uri']}/?" + urllib.parse.urlencode({"state": query["state"], "code": "c"})
    threading.Thread(target=lambda: urllib.request.urlopen(back).read()).start()


google = HTTPServer(("127.0.0.1", 0), Google)
base = f"http://127.0.0.1:{google.server_port}"
threading.Thread(target=google.serve_forever, daemon=True).start()
yt.TOKEN_URL, yt.API, yt.UPLOAD_URL = f"{base}/token", base, f"{base}/upload"
yt.webbrowser.open = browser

with tempfile.TemporaryDirectory() as folder:
    yt.CONFIG = Path(folder)
    (yt.CONFIG / "client.json").write_text(json.dumps({"installed": {"client_id": "i", "client_secret": "s"}}))
    clip = yt.CONFIG / "clip.mp4"
    clip.write_bytes(b"video" * 1000)

    Google.channel = "someone-else"
    assert refused(yt.login) and not (yt.CONFIG / "token.json").exists()
    Google.channel = yt.CHANNEL
    yt.login()
    assert (yt.CONFIG / "token.json").stat().st_mode & 0o777 == 0o600

    at = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
    yt.upload(SimpleNamespace(file=clip, title="Tîtle", description="#Shorts", at=at))
    assert seen["clip"] == clip.read_bytes()
    assert seen["meta"]["status"]["privacyStatus"] == "private"
    assert seen["meta"]["status"]["publishAt"].endswith("Z")

assert "publishAt" not in yt.metadata("t", "", None)["status"]
assert yt.metadata("t", "", "2099-01-01T21:30+03:00")["status"]["publishAt"] == "2099-01-01T18:30:00Z"
assert refused(yt.metadata, "t", "", "2020-01-01 10:00")
assert refused(yt.metadata, "t", "", "tomorrow")
assert refused(yt.metadata, "x" * 101, "", None)
print("ok")
