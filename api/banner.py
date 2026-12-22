"""The live profile banner: drawn for each visit with Kuala Lumpur's time and weather. Runs on Vercel at /banner.svg."""
import datetime as dt, os, sys, time
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import weather  # noqa: E402

KL = dt.timezone(dt.timedelta(hours=8))
FRESH, STALE, RETRY = 600, 3 * 3600, 60  # seconds: reuse the weather, still trust it when the service is down, wait after a failure
BACKUP = "https://raw.githubusercontent.com/CYJienn/CYJienn/weather/weather.svg"  # drawn by GitHub Actions
saved = {"data": None, "at": -1e9, "tried": -1e9}


def latest():
    """The weather, at most ten minutes old. None when there is none we can trust."""
    t = time.monotonic()
    if t - saved["at"] > FRESH and t - saved["tried"] > RETRY:
        saved["tried"] = t
        try:
            d = weather.fetch(tries=1, timeout=2.5)
            c, clock = d["current"], lambda k: dt.datetime.fromisoformat(d["daily"][k][0]).time()
            saved.update(data=(int(c["weather_code"]), int(c["cloud_cover"]), round(c["temperature_2m"]), clock("sunrise"), clock("sunset")), at=t)
        except Exception as e:  # the banner still works without weather
            print("weather failed:", repr(e))
    return saved["data"] if t - saved["at"] <= STALE else None


def draw():
    data = latest()
    at = dt.datetime.now(KL).replace(tzinfo=None)
    code, cloud, temp, up, down = data or (2, 40, None, dt.time(7, 10), dt.time(19, 15))
    phase = weather.phase_at(at, dt.datetime.combine(at, up), dt.datetime.combine(at, down))
    return weather.banner(phase, code, cloud, temp, at, live=True)[0]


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
