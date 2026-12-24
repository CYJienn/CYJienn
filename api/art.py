"""My contribution year, drawn from GitHub's current numbers for each visit: the city, the arcade game and Byte.

Runs on Vercel at /live/city-light.svg, /live/arcade-dark.svg, /live/pet-light.svg and so on.
/live/days.json has the numbers themselves; api/snake.js uses it.
"""
import datetime as dt, json, os, re, sys, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import arcade, city, contrib, pet  # noqa: E402,E401

USER = "CYJienn"
FRESH, STALE = 60, 6 * 3600  # seconds: reuse the numbers, and still show them when GitHub does not answer
BACKUP = f"https://raw.githubusercontent.com/{USER}/{USER}/output/"  # drawn once a day by GitHub Actions
saved, lock = {"days": None, "at": -1e9}, threading.Lock()


def year():
    """[(date, count, level)], at most a minute old."""
    with lock:
        t = time.monotonic()
        if t - saved["at"] > FRESH:
            try:
                saved.update(days=contrib.calendar(USER, timeout=5), at=t)
            except Exception as e:
                print("contributions failed:", repr(e))
                if not saved["days"] or t - saved["at"] > STALE:
                    raise
        return saved["days"]


def draw(name, theme):
    data = [(d, n) for d, n, _ in year()]
    if name == "city":
        return city.city(data, city.THEMES[theme])
    if name == "arcade":
        return arcade.arcade(data, arcade.THEMES[theme])[0]
    return pet.pet(*pet.state(data), pet.THEMES[theme], theme == "dark")


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        want = re.search(r"\b(city|arcade|pet)-(light|dark)\.svg|\bdays\.json", urllib.parse.unquote(self.path))
        if not want:
            return self.reply(404, "text/plain", b"no such picture")
        try:
            if want[1]:
                self.reply(200, "image/svg+xml; charset=utf-8", draw(want[1], want[2]).encode())
            else:
                self.reply(200, "application/json", json.dumps([(str(d), n, level) for d, n, level in year()]).encode())
        except Exception as e:
            print("drawing failed:", repr(e))
            if want[1]:
                self.reply(302, "text/plain", b"", BACKUP + want[0])
            else:
                self.reply(503, "text/plain", b"no numbers right now")

    def reply(self, status, kind, body, location=None):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache, no-store, max-age=0, must-revalidate")
        if status == 200:
            self.send_header("Vercel-CDN-Cache-Control", "max-age=60")  # one drawing a minute is enough for everyone
        if location:
            self.send_header("Location", location)
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(body)

    do_HEAD = do_GET
