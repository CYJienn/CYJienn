"""Draws my contribution year as a 3D pixel city (light + dark SVG). Standard library only.

Usage: python scripts/city.py <github-user> <output-dir>
Uses the GraphQL API when GITHUB_TOKEN is set, otherwise the public contributions page.
"""
import datetime as dt, json, os, re, sys, urllib.request

USER, OUT = sys.argv[1], sys.argv[2]
FONT = "'Segoe UI',-apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif"


def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-city", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def days():
    """[(date, count)] for the last year, oldest first."""
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        q = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"
        r = json.loads(get("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": USER}}).encode(), {"Authorization": f"Bearer {token}"}))
        weeks = r["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        out = [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]
    else:
        html = get(f"https://github.com/users/{USER}/contributions")
        ids = {}
        for td in re.findall(r"<td[^>]*data-date=[^>]*>", html):
            ids[re.search(r'\bid="([^"]+)"', td)[1]] = re.search(r'data-date="([^"]+)"', td)[1]
        out = []
        for ref, text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)<', html):
            if ref in ids:
                n = re.match(r"\s*([\d,]+) contribution", text)
                out.append((ids[ref], int(n[1].replace(",", "")) if n else 0))
    out = sorted((dt.date.fromisoformat(d), n) for d, n in out)
    if len(out) < 300:
        raise SystemExit(f"only {len(out)} days found, refusing to draw a broken city")
    return out


THEMES = {
    "light": dict(bg1="#eaf2fd", bg2="#fdf1e6", ground="#d3e6d3", edge="#a5c7ab", edge2="#8db596", tile="#c3dbc6", ink="#1c2541", sub="#4a5678", line="#c9d6ee",
                  tops=["#bccaf0", "#9db0e4", "#7f97d8", "#ec8a7f"], left=["#8da0d3", "#7088c6", "#566fb5", "#c75c51"], right=["#a5b6e4", "#869cd8", "#6a83c9", "#db7166"], win="#fff7dc", pole="#4a5678"),
    "dark": dict(bg1="#0d1330", bg2="#2b2850", ground="#16303c", edge="#0f222d", edge2="#0b1a23", tile="#1d3c48", ink="#f3f5ff", sub="#b3bddb", line="#26325c",
                 tops=["#5068ad", "#6f87cf", "#a0b4f2", "#ffb3a6"], left=["#2b3a6e", "#364a89", "#4c62a8", "#b65a50"], right=["#3b4f91", "#4c63ae", "#6b83cc", "#dc7a6e"], win="#ffd88a", pole="#cfd8ff"),
}
W, H = 1200, 470
WX, WY, DX, DY = 18.6, 3.1, -11.5, 11.0  # one week / one day on the ground
OX, OY = 118, 178
S = 0.84  # how much of its lot a building fills


def P(w, d):
    return OX + w * WX + d * DX, OY + w * WY + d * DY


def poly(pts, fill, extra=""):
    return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in pts)}z" fill="{fill}"{extra}/>'


def city(data, t):
    first = data[0][0]
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    lots = [((d - start).days // 7, (d - start).days % 7, n, d) for d, n in data]
    nw = max(l[0] for l in lots) + 1
    peak = max(n for *_, n, _ in lots) or 1
    total, active = sum(l[2] for l in lots), sum(1 for l in lots if l[2])
    run = best = 0
    for *_, n, _ in lots:
        run = run + 1 if n else 0
        best = max(best, run)

    s = f'<rect width="{W}" height="{H}" fill="url(#g)"/>'
    a, b, c, d = P(-.6, -.6), P(nw + .6, -.6), P(nw + .6, 7.6), P(-.6, 7.6)
    s += poly([d, c, (c[0], c[1] + 16), (d[0], d[1] + 16)], t["edge"]) + poly([b, c, (c[0], c[1] + 16), (b[0], b[1] + 16)], t["edge2"]) + poly([a, b, c, d], t["ground"])
    flat = ""
    for w, dd, n, _ in lots:
        if not n:
            q = [P(w + .12, dd + .12), P(w + S, dd + .12), P(w + S, dd + S), P(w + .12, dd + S)]
            flat += "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in q) + "z"
    s += f'<path d="{flat}" fill="{t["tile"]}"/>'

    flagged = False
    for w, dd, n, day in sorted((l for l in lots if l[2]), key=lambda l: P(l[0], l[1])[1]):
        k = (n / peak) ** .55
        h, lv = 12 + 118 * k, 3 if n == peak else min(2, int(k * 3.2))
        A, B, C, D = P(w + .1, dd + .1), P(w + S, dd + .1), P(w + S, dd + S), P(w + .1, dd + S)
        up = lambda p: (p[0], p[1] - h)
        g = poly([D, C, up(C), up(D)], t["right"][lv]) + poly([B, C, up(C), up(B)], t["left"][lv]) + poly([up(A), up(B), up(C), up(D)], t["tops"][lv])
        win = ""
        for f in range(int((h - 8) // 9)):
            for col in (.2, .58):
                if (w * 7 + dd * 3 + f * 5 + int(col * 10)) % 4:
                    x = D[0] + (C[0] - D[0]) * col
                    y = D[1] + (C[1] - D[1]) * col - 8 - f * 9
                    win += f"M{x:.1f} {y:.1f}h3v-4h-3z"
        if win:
            g += f'<path class="w w{(w + dd) % 3}" d="{win}" fill="{t["win"]}"/>'
        if n == peak and not flagged:
            flagged = True
            x, y = (A[0] + C[0]) / 2, (A[1] + C[1]) / 2 - h
            g += f'<path d="M{x:.1f} {y:.1f}v-30h2v30z" fill="{t["pole"]}"/><path class="flag" d="M{x + 2:.1f} {y - 30:.1f}l18 6l-18 6z" fill="#ffc44d"/>'
        s += f'<g class="b" style="animation-delay:{w * .045 + dd * .03:.2f}s">{g}</g>'

    # month names along the front edge
    seen, last = None, -9
    for w in range(nw - 1):
        m = start + dt.timedelta(days=w * 7 + 6)
        if m.month != seen and w - last > 2 and (seen or m.day <= 14):
            x, y = P(w, 8.2)
            s += f'<text x="{x:.0f}" y="{y + 30:.0f}" font-size="15" fill="{t["sub"]}">{m:%b}</text>'
            last = w
        seen = m.month
    s += f'<text x="48" y="66" font-size="34" font-weight="700" fill="{t["ink"]}">{total:,} contributions</text>'
    s += f'<text x="48" y="97" font-size="19" fill="{t["sub"]}">{active} active days in the last year, busiest day {peak}, longest streak {best} days</text>'
    css = """@keyframes rise{0%{transform:scaleY(0)}5%{transform:scaleY(1.06)}7%,92%{transform:scaleY(1)}97%,100%{transform:scaleY(0)}}
@keyframes w{50%{opacity:.35}}@keyframes flag{50%{transform:skewY(9deg) scaleX(.86)}}
.b{transform-box:fill-box;transform-origin:50% 100%;animation:rise 22s cubic-bezier(.3,.7,.3,1) infinite both}
.w{animation:w 6s ease-in-out infinite}.w1{animation-delay:-2s}.w2{animation-delay:-4s}
.flag{transform-box:fill-box;transform-origin:0 50%;animation:flag 1.6s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""
    label = f"{total:,} contributions in the last year drawn as a 3D city"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{label}"><style>{css}</style>'
            f'<defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="{t["bg1"]}"/><stop offset="1" stop-color="{t["bg2"]}"/></linearGradient><clipPath id="r"><rect width="{W}" height="{H}" rx="18"/></clipPath></defs>'
            f'<g clip-path="url(#r)" font-family="{FONT}">{s}</g><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="17" fill="none" stroke="{t["line"]}" stroke-width="2"/></svg>')


data = days()
os.makedirs(OUT, exist_ok=True)
for name, theme in THEMES.items():
    with open(os.path.join(OUT, f"city-{name}.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(city(data, theme))
print(f"{len(data)} days, {sum(n for _, n in data)} contributions")
