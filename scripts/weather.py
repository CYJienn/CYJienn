"""Draws the profile banner with the real time of day and weather in Kuala Lumpur.

Usage: python scripts/weather.py <output-dir> [phase code cloud temp]   (the extra values are for testing)
Real readings come from the airport weather stations (METAR, via aviationweather.gov): Subang first, then KLIA.
Sunrise, sunset, high clouds and a fallback come from Open-Meteo.com (CC BY 4.0). Standard library only.
"""
import datetime as dt, json, os, random, re, sys, time, urllib.request

from pixel import CLOUD, CLOUD2, DAY, NIGHT, SANS, SUNSET, R, front, orb, px, runs, scenery, train, word

MODEL = ("https://api.open-meteo.com/v1/forecast?latitude=3.139&longitude=101.687&timezone=Asia%2FKuala_Lumpur"
       "&forecast_days=1&current=temperature_2m,weather_code,cloud_cover,cloud_cover_low,cloud_cover_mid,cloud_cover_high&daily=sunrise,sunset")
STATIONS = ("WMSA", "WMKK")  # Subang is 15 km from the city centre, KLIA 45 km
METAR = f"https://aviationweather.gov/api/data/metar?ids={','.join(STATIONS)}&format=raw&hours=3"
KL = dt.timezone(dt.timedelta(hours=8))
NAMES = {0: "Clear sky", 1: "Mostly clear", 2: "Partly cloudy", 3: "Cloudy", 5: "Hazy", 10: "Misty", 17: "Thunder nearby", 45: "Fog", 48: "Fog", 51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
         61: "Light rain", 63: "Rain", 65: "Heavy rain", 80: "Light showers", 81: "Showers", 82: "Heavy showers", 95: "Thunderstorm", 96: "Thunderstorm", 99: "Thunderstorm"}

MINUTES = 180  # how long the live clock can tick


def get(url, tries=1, timeout=20):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "profile-banner"}), timeout=timeout) as r:
                return r.read().decode()
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(4 * (attempt + 1))


def reading(line):
    """One station report (METAR) as (code, cloud %, temperature). The code is None when nothing is falling or in the air."""
    words = re.split(r" (?:TEMPO|BECMG|NOSIG|RMK)\b", line)[0].split()[3:]  # leave out what is only expected later
    temp = next(int(m[1].replace("M", "-")) for w in words if (m := re.fullmatch(r"(M?\d\d)/(M?\d\d|//)?", w)))
    cloud = max([{"FEW": 20, "SCT": 45, "BKN": 75, "OVC": 100, "VV0": 100}.get(w[:3], 0) for w in words])
    code = None
    for w in words:
        m = re.fullmatch(r"([-+]|VC)?((?:TS|SH|MI|BC|PR|DR|BL|FZ)?)((?:DZ|RA|GR|GS|UP|BR|FG|HZ|FU|DU|SA)*)", w)
        if not m or not (m[2] or m[3]):
            continue
        near, level = m[1] == "VC", {"-": 0, "+": 2}.get(m[1], 1)
        falling = any(k in m[3] for k in ("RA", "DZ", "GR", "GS", "UP"))
        if m[2] == "TS":
            c = 95 if falling and not near else 17
        elif near:
            continue  # showers in the distance: not raining here
        elif falling:
            c = (80, 81, 82)[level] if m[2] == "SH" else (61, 63, 65)[level] if "RA" in m[3] else (51, 53, 55)[level]
        else:
            c = 45 if m[3] == "FG" and not m[2] else 10 if m[3] in ("BR", "FG") else 5 if m[3] in ("HZ", "FU", "DU", "SA") else None
        code = max(code or 0, c or 0, key=lambda k: (k >= 95, k >= 51, k == 17, k)) or None
    return code, cloud, temp


def station(text, utc):
    """The newest report from the closest station that has a recent one, or None."""
    for name in STATIONS:
        found = []
        for line in text.splitlines():
            m = re.match(rf"(?:METAR|SPECI) (?:COR )?{name} (?:COR )?(\d\d)(\d\d)(\d\d)Z ", line)
            if not m or " NIL" in line:
                continue
            day = next((d for d in (utc, utc - dt.timedelta(days=1)) if d.day == int(m[1])), None)
            at = day and day.replace(hour=int(m[2]), minute=int(m[3]), second=0, microsecond=0)
            if at and -600 <= (utc - at).total_seconds() <= 100 * 60:
                found.append((at, line.replace(" COR ", " ")))
        for at, line in sorted(found, reverse=True):
            try:
                return reading(line)
            except (StopIteration, ValueError):
                continue  # incomplete report
    return None


def combine(seen, model):
    """(code, cloud, temp) from the station, with the computer model filling the gaps. None when neither is there."""
    m = model and model["current"]
    if not seen:
        return m and (int(m["weather_code"]), int(m["cloud_cover"]), round(m["temperature_2m"]))
    code, cloud, temp = seen
    if m:  # stations only report low clouds and storm clouds, so stack the higher layers on top (the highest ones are thin)
        cloud = round(100 - (100 - cloud) * (1 - m["cloud_cover_mid"] / 100) * (1 - m["cloud_cover_high"] * .6 / 100))
    if code is None:
        code = 0 if cloud < 12 else 1 if cloud < 35 else 2 if cloud < 75 else 3
    return code, cloud, temp


def sun(model, at):
    """Sunrise and sunset on the day of at."""
    t = [dt.datetime.fromisoformat(model["daily"][k][0]).time() for k in ("sunrise", "sunset")] if model else (dt.time(7, 10), dt.time(19, 15))
    return [dt.datetime.combine(at, k) for k in t]


def phase_at(at, up, down):
    near = dt.timedelta(minutes=40)
    return "dawn" if abs(at - up) <= near else "dusk" if abs(at - down) <= near else "day" if up < at < down else "night"


def now():
    model = json.loads(get(MODEL, 4))
    try:
        seen = station(get(METAR, 3), dt.datetime.now(dt.timezone.utc))
    except OSError as e:
        seen = print("no station reading:", e)
    at = dt.datetime.now(KL).replace(tzinfo=None)
    return phase_at(at, *sun(model, at)), *combine(seen, model), at


def clock(at):
    return f"{at:%I:%M %p}".lstrip("0").lower()


def mix(a, b, k):
    if not (isinstance(a, str) and a.startswith("#") and a != "#"):
        return a
    p = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(p(a), p(b)))


def rain(n, length, seed, cls, opacity, col):
    rnd = random.Random(seed)
    d = ""
    for _ in range(n):
        x, y = rnd.randrange(-30, 410) * 3, rnd.randrange(0, 130) * 3
        for top in (y - 390, y):  # two copies, so the loop has no seam
            d += f"M{x} {top}h3v{length}h-3z"
    return f'<path class="{cls}" d="{d}" fill="{col}" opacity="{opacity}"/>'


UMBRELLA = [".......rr.......", "....rrrrrrrr....", "..rrrwwrrwwrrr..", ".rrrwwwrrwwwrrr.", "rrrrwwwrrwwwrrrr", "r..rr..rr..rr..r"]


def banner(phase, code, cloud, temp, at, live=False):
    """live: the clock is right when the picture is drawn, and ticks. Without a temp, only the place and time are shown."""
    storm, wet = code >= 95 or code == 17, 51 <= code
    fog = code in (5, 10, 45, 48)
    grey = 1 if wet or code in (45, 48) else max(.55 if storm or fog else 0, (cloud - 60) / 40 * .7)
    dark = phase == "night"
    if dark:
        sky, P = NIGHT["sky"], dict(NIGHT)
    elif phase == "day":
        sky, P = DAY["sky"], dict(DAY)
    else:
        sky = SUNSET if phase == "dusk" else [mix(c, "#cfe0f5", .35) for c in SUNSET]
        P = {k: v if k == "sky" else mix(v, NIGHT[k], .45) for k, v in DAY.items()}
        P["win"] = "#ffe2a0"
    murk = "#1a2138" if dark else "#7f8ea6" if phase == "day" else "#6d6a8c"
    sky = [mix(c, murk, grey * (.85 if storm else .7)) for c in sky]
    for k in ("far", "mid", "h1", "h2", "h3", "g"):
        P[k] = mix(P[k], murk, grey * .28)
    light_text = dark or phase != "day" or grey > .6
    ink, sub, shd = ("#ffffff", "#e3e9fb", "#141a33") if light_text else ("#1c2541", "#34436b", "#ffffff")

    s = "".join(R(0, i * 54, 1200, 390 - i * 54, c) for i, c in enumerate(sky))
    if dark and grey < .8:
        rnd = random.Random(21)
        for _ in range(70 if grey < .3 else 25):
            z = rnd.choice([3, 3, 3, 6])
            s += R(rnd.randrange(3, 197) * 6, rnd.randrange(2, 34) * 6, z, z, "#dfe6ff", f' class="s" style="animation-delay:-{rnd.random() * 5:.1f}s"')
    cc = mix("#3b4a7d" if dark else "#ffffff", murk, grey * .55)
    sheets = [(CLOUD, 8, 150, 95, -20, .8), (CLOUD2, 8, 46, 130, -88, .8), (CLOUD2, 7, 206, 110, -58, .55), (CLOUD, 6, 96, 150, -120, .5)]
    if cloud > 55 or wet:
        sheets += [(CLOUD, 13, -8, 120, -t, .75) for t in (8, 38, 68, 98)] + [(CLOUD2, 14, 24, 160, -t, .6) for t in (20, 75, 130)]
    elif cloud < 15:
        sheets = sheets[1:2]
    for rows, u, y, dur, dl, op in sheets:
        s += f'<g class="c" opacity="{op}" style="animation-duration:{dur}s;animation-delay:{dl}s">{px(rows, u, {"#": cc}, 0, y)}</g>'
    s += orb("#e9edfb", "#b9c7f5", "#8fa6e6", "o") if dark else orb("#fff6d6", "#ffe08a", "#7f97d8", "o")
    if wet:
        s += f'<g class="bob">{px(UMBRELLA, 11, {"r": "#e0564a", "w": "#f7d9d0"}, 926, -14)}</g>'
    s += scenery(P, dark)
    if storm:
        bolt = "M0 0h24l-18 54h24l-48 78l12-54h-24z"
        s = s.replace('<path fill="' + P["h1"], f'<path class="bolt" transform="translate(664 66)" d="{bolt}" fill="#ffe89a"/><path class="bolt b2" transform="translate(860 90) scale(.8)" d="{bolt}" fill="#ffe89a"/><path fill="' + P["h1"], 1)
    s += train().replace(' class="nt"', "" if dark or phase != "day" or grey > .6 else ' opacity="0"') + front(P)
    if fog:
        for i, (y, dur) in enumerate([(120, 46), (190, 60), (250, 38), (310, 54)]):
            s += f'<g class="fog" style="animation-duration:{dur}s;animation-delay:-{i * 13}s">{R(-300, y, 900, 36, "#eef1f7", chr(32) + "rx=" + chr(34) + "18" + chr(34))}{R(700, y + 18, 800, 30, "#eef1f7", chr(32) + "rx=" + chr(34) + "15" + chr(34))}</g>'
    if wet:
        heavy = 1.6 if storm or code in (55, 65, 82) else .6 if code in (51, 61, 80) else 1
        col = "#c9d8f5" if light_text else "#6f86ad"
        s += rain(int(90 * heavy), 15, 3, "r1", .75, col) + rain(int(70 * heavy), 9, 4, "r2", .5, col)
    if storm:
        s += '<rect class="flash" width="1200" height="390" fill="#eef2ff"/>'

    n = runs(word("Chua Yu Jien"), 8, 64, 72)["#"]
    s += f'<path fill="{shd}" transform="translate(3 3)" d="{n}"/><path fill="{ink}" d="{n}"/>'
    for i, l in enumerate(["I build AI agents that do real jobs", "I build web apps for everyday problems", "I build mobile apps with friends"], 1):
        s += f'<g class="say say{i}"><text x="64" y="176" font-family="{SANS}" font-size="29" font-weight="600" fill="{sub}" stroke="{shd}" stroke-opacity=".55" stroke-width="4" stroke-linejoin="round" paint-order="stroke">{l}</text></g>'
    label = "Kuala Lumpur" + ("" if temp is None else f" · {temp}°C · {NAMES.get(code, 'Cloudy')}") + (" ·" if live else f" · updated {clock(at)}")
    end = 54 + len(label) * 10  # where the label stops; the ticking clock follows it
    w = end + 88 if live else end
    s += (f'<rect x="64" y="200" width="{w}" height="38" rx="19" fill="{shd}" fill-opacity="{.55 if light_text else .7}"/><circle class="live" cx="85" cy="219" r="6" fill="#e0564a"/>'
          f'<text x="102" y="226" font-family="{SANS}" font-size="20" font-weight="600" fill="{ink}" textLength="{end - 58}" lengthAdjust="spacingAndGlyphs">{label}</text>')
    if live:  # one line per minute; the strip moves up a line each time the minute changes
        lines = "".join(f'<tspan x="{end + 52}" y="{226 + i * 40}">{clock(at + dt.timedelta(minutes=i))}</tspan>' for i in range(MINUTES))
        s += f'<clipPath id="k"><rect x="{end + 40}" y="202" width="110" height="34"/></clipPath><g clip-path="url(#k)"><text class="tick" font-family="{SANS}" font-size="20" font-weight="600" fill="{ink}">{lines}</text></g>'
        label += " " + clock(at)

    css = """@keyframes drift{from{transform:translateX(-220px)}to{transform:translateX(1360px)}}@keyframes bob{50%{transform:translateY(-8px)}}
@keyframes blink{0%,93%,100%{transform:scaleY(1)}95.5%,97%{transform:scaleY(.12)}}@keyframes glow{50%{opacity:.42;transform:scale(1.07)}}
@keyframes tw{50%{opacity:.15}}@keyframes win{50%{opacity:.55}}@keyframes sway{0%,100%{transform:rotate(-1.5deg)}50%{transform:rotate(2deg)}}
@keyframes say{0%{opacity:0;transform:translateY(10px)}4%,29%{opacity:1;transform:none}33.3%,100%{opacity:0;transform:translateY(-10px)}}
@keyframes train{0%{transform:translateX(-460px)}62%,100%{transform:translateX(1260px)}}@keyframes fall{to{transform:translate(-39px,390px)}}
@keyframes bolt{0%,60%,63%,100%{opacity:0}60.5%,62%{opacity:1}}@keyframes flash{0%,60%,64%,100%{opacity:0}61%{opacity:.32}}@keyframes fog{0%,100%{transform:translateX(-120px)}50%{transform:translateX(120px)}}
.c{animation:drift linear infinite}.bob{animation:bob 7s ease-in-out infinite}.eye{transform-box:fill-box;transform-origin:center;animation:blink 6s infinite}
.halo{opacity:.28;transform-box:fill-box;transform-origin:center;animation:glow 7s ease-in-out infinite}.s{animation:tw 5s ease-in-out infinite}
.w{animation:win 9s ease-in-out infinite}.w1{animation-delay:-3s}.w2{animation-delay:-6s}.p{transform-box:fill-box;transform-origin:30% 100%;animation:sway 5s ease-in-out infinite}
.say{opacity:0;animation:say 15s infinite}.say2{animation-delay:5s}.say3{animation-delay:10s}.train{animation:train 19s linear -3s infinite}.live{animation:tw 2.4s ease-in-out infinite}
.r1{animation:fall .9s linear infinite}.r2{animation:fall 1.4s linear infinite}.bolt{opacity:0;animation:bolt 9s linear infinite}.b2{animation-delay:-4.5s}.flash{opacity:0;animation:flash 4.5s linear -1.8s infinite}
.fog{opacity:.4;animation:fog ease-in-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.say1{opacity:1}.train{transform:translateX(240px)}}"""
    if live:
        css = f"@keyframes tick{{to{{transform:translateY(-{(MINUTES - 1) * 40}px)}}}}.tick{{animation:tick {(MINUTES - 1) * 60}s steps({MINUTES - 1}) -{at.second}s forwards}}" + css
    alt = f"Chua Yu Jien. I build AI agents, web apps and mobile apps. Pixel skyline of {label}."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 390" role="img" aria-label="{alt}"><style>{css}</style><clipPath id="r"><rect width="1200" height="390" rx="18"/></clipPath>'
            f'<g clip-path="url(#r)" shape-rendering="crispEdges">{s}</g><rect x="1" y="1" width="1198" height="388" rx="17" fill="none" stroke="{mix(sky[1], "#808aa8", .3)}" stroke-width="2"/></svg>'), label


if __name__ == "__main__":
    out = sys.argv[1]
    v = (sys.argv[2], *map(int, sys.argv[3:6]), dt.datetime(2026, 1, 1, 17, 30)) if len(sys.argv) > 2 else now()
    svg, label = banner(*v)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "weather.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    print(v[0], label)
