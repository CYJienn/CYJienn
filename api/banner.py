"""The live profile banner: drawn for each visit with Kuala Lumpur's time and weather. Runs on Vercel at /banner.svg."""
import datetime as dt, json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import weather  # noqa: E402

FRESH, STALE, RETRY = 300, 3 * 3600, 60  # seconds: reuse an answer, still trust the model when it is down, wait after a failure
BACKUP = "https://raw.githubusercontent.com/CYJienn/CYJienn/weather/weather.svg"  # drawn by GitHub Actions
saved = {url: {"text": None, "at": -1e9, "tried": -1e9} for url in (weather.METAR, weather.MODEL)}


def refresh(url):
    s, t = saved[url], time.monotonic()
    if t - s["at"] > FRESH and t - s["tried"] > RETRY:
        s["tried"] = t
        try:
            text = weather.get(url, timeout=2.5)
            if url == weather.MODEL:
                weather.combine(None, json.loads(text)), weather.sun(json.loads(text), dt.datetime.now())  # is it complete?
            elif "METAR" not in text:
                raise ValueError("no reports")
            s.update(text=text, at=t)
        except Exception as e:  # the banner still works without it
            print("weather failed:", url[:40], repr(e))


def draw():
    jobs = [threading.Thread(target=refresh, args=(url,)) for url in saved]
    [j.start() for j in jobs], [j.join() for j in jobs]
    m, at = saved[weather.MODEL], dt.datetime.now(weather.KL).replace(tzinfo=None)
    model = json.loads(m["text"]) if m["text"] and time.monotonic() - m["at"] <= STALE else None
    seen = weather.station(saved[weather.METAR]["text"] or "", dt.datetime.now(dt.timezone.utc))
    return weather.banner(weather.phase_at(at, *weather.sun(model, at)), *(weather.combine(seen, model) or (2, 40, None)), at, live=True)[0]


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            body = draw().encode()
        except Exception as e:
            print("drawing failed:", repr(e))
            self.send_response(302)
            self.send_header("Location", BACKUP)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
        self.send_header("Cache-Control", "no-cache, no-store, max-age=0, must-revalidate")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(body)

    do_HEAD = do_GET
