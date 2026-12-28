#!/usr/bin/env python3
"""Upload one clip to the studio's YouTube channel through YouTube's own API. Free, no packages to install.

One-time setup:
  1. In Google Cloud, create a project, enable "YouTube Data API v3", choose the Personal audience, and create a
     Desktop OAuth client. Personal is chosen once, at creation; its login does not run out after 7 days.
  2. Save the downloaded JSON as ~/.config/lorebound-youtube/client.json
  3. python3 tools/youtube_upload.py login      (opens the browser; pick the studio channel)

Then:
  python3 tools/youtube_upload.py upload clip_9x16.mp4 --title "..." --description "... #Shorts" --at "2026-12-28 21:30"

--at is this computer's local time, and YouTube publishes the clip itself, so the computer can be off by then.
Without --at the clip stays private. A vertical clip of up to 3 minutes becomes a Short by itself.
The client and token files are secrets: they stay in ~/.config, never in this public repo.
"""
import argparse
import base64
import hashlib
import http.server
import json
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timedelta, timezone
from pathlib import Path

CHANNEL = "UCc9bc8XdWgdeF0v12QG1JQQ"  # "ege oz", the studio channel; login refuses any other
CONFIG = Path.home() / ".config" / "lorebound-youtube"
SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/youtube/v3"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"


def call(url, data=None, headers=None, method=None, timeout=60):
    request = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.headers, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        sys.exit(f"Google answered {error.code}: {error.read().decode(errors='replace')}")


def client():
    path = CONFIG / "client.json"
    if not path.exists():
        sys.exit(f"Missing {path}. See the setup steps at the top of this script.")
    data = json.loads(path.read_text())
    if "installed" not in data:
        sys.exit(f"{path} is not a Desktop client. Create an OAuth client of type Desktop app.")
    return data["installed"]


def token_request(**fields):
    app = client()
    fields.update(client_id=app["client_id"], client_secret=app["client_secret"])
    return call(TOKEN_URL, urllib.parse.urlencode(fields).encode())[1]


def login():
    app, answer = client(), {}
    state, verifier = secrets.token_urlsafe(24), secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()

    class Callback(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
            ours = query.get("state") == state
            if ours:
                answer.update(query)
            self.send_response(200 if ours else 400)
            self.end_headers()
            self.wfile.write(b"Done. You can close this tab." if ours else b"Not the login answer.")

        def log_message(self, *args):  # the default log would print the login code
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Callback)
    redirect = f"http://127.0.0.1:{server.server_port}"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(dict(
        client_id=app["client_id"], redirect_uri=redirect, response_type="code", scope=SCOPES, state=state,
        code_challenge=challenge, code_challenge_method="S256", access_type="offline", prompt="consent"))
    print(f"Opening the browser. If nothing opens, visit:\n{url}")
    webbrowser.open(url)
    while not answer:
        server.handle_request()
    if "code" not in answer:
        sys.exit(f"Login was not completed: {answer.get('error')}")

    token = token_request(grant_type="authorization_code", code=answer["code"], code_verifier=verifier,
                          redirect_uri=redirect)
    channels = call(f"{API}/channels?part=snippet&mine=true",
                    headers={"Authorization": f"Bearer {token['access_token']}"})[1].get("items", [])
    if [c["id"] for c in channels] != [CHANNEL]:
        names = ", ".join(c["snippet"]["title"] for c in channels) or "no channel"
        sys.exit(f"That login is for {names}, not the studio channel. Nothing was saved; run login again.")
    path = CONFIG / "token.json"
    path.touch(mode=0o600)
    path.chmod(0o600)
    path.write_text(json.dumps({"refresh_token": token["refresh_token"]}))
    print(f"Logged in to {channels[0]['snippet']['title']}.")


def metadata(title, description, at, now=None):
    if not title.strip() or len(title) > 100 or set("<>") & set(title):
        sys.exit("The title must be 1 to 100 characters, without < or >.")
    if len(description.encode()) > 5000 or set("<>") & set(description):
        sys.exit("The description must be at most 5000 bytes, without < or >.")
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False}
    if at:
        try:
            when = datetime.fromisoformat(at).astimezone(timezone.utc)
        except ValueError:
            sys.exit('--at must look like "2026-12-28 21:30".')
        if when < (now or datetime.now(timezone.utc)) + timedelta(minutes=15):
            sys.exit("--at must be at least 15 minutes from now, so the upload finishes first.")
        status["publishAt"] = when.strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"snippet": {"title": title, "description": description, "categoryId": "20"}, "status": status}


def upload(args):
    body = metadata(args.title, args.description, args.at)
    if not args.file.is_file():
        sys.exit(f"No such file: {args.file}")
    token_file = CONFIG / "token.json"
    if not token_file.exists():
        sys.exit("Not logged in yet. Run: python3 tools/youtube_upload.py login")
    access = token_request(grant_type="refresh_token", **json.loads(token_file.read_text()))["access_token"]
    size = args.file.stat().st_size
    headers, _ = call(UPLOAD_URL, json.dumps(body).encode(), {
        "Authorization": f"Bearer {access}", "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"})
    # ponytail: one PUT, no resume. Clips are under 50 MB; add Content-Range resuming if uploads start to break.
    try:
        with args.file.open("rb") as clip:
            video = call(headers["Location"], clip, {"Content-Length": str(size), "Content-Type": "video/mp4"},
                         "PUT", timeout=600)[1]
    except OSError as error:
        sys.exit(f"The connection broke: {error}. Check YouTube Studio before you retry, the clip may be there.")
    print(f"https://youtu.be/{video['id']}")
    print(f"Publishes at {video['status']['publishAt']}" if video["status"].get("publishAt") else "Private, not scheduled")


def main():
    parser = argparse.ArgumentParser(description="Upload a clip to the studio's YouTube channel.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("login", help="one-time browser login")
    up = commands.add_parser("upload", help="upload one clip, private unless --at is given")
    up.add_argument("file", type=Path)
    up.add_argument("--title", required=True)
    up.add_argument("--description", default="")
    up.add_argument("--at", help='publish time, local, e.g. "2026-12-28 21:30"')
    args = parser.parse_args()
    login() if args.command == "login" else upload(args)


if __name__ == "__main__":
    main()
