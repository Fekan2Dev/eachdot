#!/usr/bin/env python3
"""Tell Bing, Yandex and other IndexNow engines which pages changed.

Run AFTER the site is published (the key file must already be live):
    python3 -I "Each Dot Brand/website/tools/indexnow.py"            # pages changed today
    python3 -I "Each Dot Brand/website/tools/indexnow.py" --all      # every page in the sitemap
"""
import datetime, json, re, sys, urllib.request
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
KEY = "e4c3d1a9b7f24c58a6d0e2f1b3c5d7e9"
sm = (WEB / "sitemap.xml").read_text()
entries = re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", sm)
today = datetime.date.today().isoformat()
urls = [u for u, d in entries if "--all" in sys.argv or d >= today]
if not urls:
    raise SystemExit("nothing changed today; use --all to send every page")
host = re.match(r"https?://([^/]+)/", urls[0]).group(1)
if host.endswith("github.io") or host.startswith("localhost"):
    raise SystemExit("IndexNow needs the site on its own domain (eachdot.org); not sent")
body = json.dumps({"host": host, "key": KEY, "keyLocation": f"https://{host}/{KEY}.txt", "urlList": urls}).encode()
req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                             headers={"Content-Type": "application/json; charset=utf-8"})
with urllib.request.urlopen(req, timeout=30) as r:
    print(r.status, f"sent {len(urls)} URLs")
