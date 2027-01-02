"""My contributions, one year after another, drawn from GitHub's current numbers for each visit: the city, the arcade game and Byte.

Runs on Vercel at /live/city-light.svg, /live/arcade-dark.svg, /live/pet-light.svg and so on.
/live/years.json has the numbers themselves; api/snake.js uses it.
"""
import os, re, sys, threading, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import arcade, city, contrib, pet  # noqa: E402,E401

USER = "CYJienn"
FRESH, PAST, STALE = 60, 3600, 6 * 3600  # seconds: reuse this year, reuse older years, and still show them when GitHub does not answer
BACKUP = f"https://raw.githubusercontent.com/{USER}/{USER}/output/"  # drawn once a day by GitHub Actions
saved, lock = {}, threading.Lock()  # {year: (numbers, when)}


def read(year, now):
    try:
        saved[year] = contrib.calendar(USER, year, now, timeout=5), time.monotonic()
    except Exception as e:
        print("contributions failed:", year, repr(e))
        if year not in saved or time.monotonic() - saved[year][1] > STALE:
            raise


def years():
    """{year: [(date, count, level)]}, this year at most a minute old."""
    with lock:
        now, t = contrib.today(), time.monotonic()
        span = range(contrib.FIRST, now.year + 1)
        old = [y for y in span if y not in saved or t - saved[y][1] > (FRESH if y == now.year else PAST)]
        if old:
            with ThreadPoolExecutor(len(old)) as pool:
                list(pool.map(lambda y: read(y, now), old))
        return {y: saved[y][0] for y in span}


def draw(name, theme):
    data = years()
    if name == "city":
        return city.city(contrib.counts(data), city.THEMES[theme])
    if name == "arcade":
        return arcade.arcade(contrib.counts(data), arcade.THEMES[theme])[0]
    return pet.pet(*pet.state(contrib.so_far(data)), pet.THEMES[theme], theme == "dark")


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        want = re.search(r"\b(city|arcade|pet)-(light|dark)\.svg|\byears\.json", urllib.parse.unquote(self.path))
        if not want:
            return self.reply(404, "text/plain", b"no such picture")
        try:
            if want[1]:
                self.reply(200, "image/svg+xml; charset=utf-8", draw(want[1], want[2]).encode())
            else:
                self.reply(200, "application/json", contrib.dump(years()).encode())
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
