"""Draws my contributions as a 3D pixel city that is rebuilt for each year in turn (light + dark SVG). Standard library only.

Usage: python scripts/city.py <github-user> <output-dir>
Uses the GraphQL API when GITHUB_TOKEN is set, otherwise the public contributions page.
"""
import datetime as dt, os, sys

from contrib import counts, today, years

FONT = "'Segoe UI',-apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif"


THEMES = {
    "light": dict(bg1="#eaf2fd", bg2="#fdf1e6", ground="#d3e6d3", edge="#a5c7ab", edge2="#8db596", tile="#c3dbc6", ink="#1c2541", sub="#4a5678", line="#c9d6ee",
                  tops=["#bccaf0", "#9db0e4", "#7f97d8", "#ec8a7f"], left=["#8da0d3", "#7088c6", "#566fb5", "#c75c51"], right=["#a5b6e4", "#869cd8", "#6a83c9", "#db7166"], win="#fff7dc", pole="#4a5678"),
    "dark": dict(bg1="#0d1330", bg2="#2b2850", ground="#16303c", edge="#0f222d", edge2="#0b1a23", tile="#1d3c48", ink="#f3f5ff", sub="#b3bddb", line="#26325c",
                 tops=["#5068ad", "#6f87cf", "#a0b4f2", "#ffb3a6"], left=["#2b3a6e", "#364a89", "#4c62a8", "#b65a50"], right=["#3b4f91", "#4c63ae", "#6b83cc", "#dc7a6e"], win="#ffd88a", pole="#cfd8ff"),
}
W, H = 1200, 500
WX, WY, DX, DY = 18.6, 3.1, -11.5, 11.0  # one week / one day on the ground
OX, OY = 118, 208
S = 0.84  # how much of its lot a building fills
SKY = 116  # the words end here, so towers and the flag stay below it
SLOT = 18  # seconds each year stays up


def P(w, d):
    return OX + w * WX + d * DX, OY + w * WY + d * DY


def poly(pts, fill, extra=""):
    return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in pts)}z" fill="{fill}"{extra}/>'


def lay(data):
    """[(week, weekday, count)] and the Sunday the first week starts on"""
    first = data[0][0]
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    return [((d - start).days // 7, (d - start).days % 7, n) for d, n in data], start


def many(n, word):
    return f"{n:,} {word}" + ("" if n == 1 else "s")


def buildings(lots, t, k, hidden):
    """one year's buildings; they rise when year k's turn starts"""
    s, flagged, peak = "", False, max(n for *_, n in lots)
    tall = lambda n: 12 + 118 * (n / peak) ** .55
    room = min([1] + [(P(w + .5, dd + .5)[1] - SKY - 32 * (n == peak)) / tall(n) for w, dd, n in lots if n])
    for w, dd, n in sorted((l for l in lots if l[2]), key=lambda l: P(l[0], l[1])[1]):
        h, lv = tall(n) * room, 3 if n == peak else min(2, int((n / peak) ** .55 * 3.2))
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
        s += f'<g class="b{hidden}" style="animation-delay:{k * SLOT + w * .045 + dd * .03:.2f}s">{g}</g>'
    return s


def words(year, lots, start, t):
    """month names along the front edge, the totals and the year"""
    s, seen, last = "", None, -9
    for w in range(max(l[0] for l in lots)):
        m = start + dt.timedelta(days=w * 7 + 6)
        if m.month != seen and w - last > 2 and (seen or m.day <= 14):
            x, y = P(w, 8.2)
            s += f'<text x="{x:.0f}" y="{y + 30:.0f}" font-size="15" fill="{t["sub"]}">{m:%b}</text>'
            last = w
        seen = m.month
    run = best = 0
    for *_, n in lots:
        run = run + 1 if n else 0
        best = max(best, run)
    active = many(sum(1 for l in lots if l[2]), "active day") + (" so far" if year == today().year else "")
    s += f'<text x="48" y="66" font-size="34" font-weight="700" fill="{t["ink"]}">{many(sum(l[2] for l in lots), "contribution")} in {year}</text>'
    s += f'<text x="48" y="97" font-size="19" fill="{t["sub"]}">{active}, busiest day {max(l[2] for l in lots)}, longest streak {many(best, "day")}</text>'
    return s + f'<text x="1152" y="92" font-size="68" font-weight="800" text-anchor="end" fill="{t["tops"][1]}">{year}</text>'


def city(years, t):
    """years: {year: [(date, count)]}, played in order, over and over"""
    plans = {y: lay(data) for y, data in years.items()}
    nw = max(l[0] for lots, _ in plans.values() for l in lots) + 1
    still = max(years, key=lambda y: sum(n for _, n in years[y]))  # the one to show when nothing may move
    T = SLOT * len(years)

    s = f'<rect width="{W}" height="{H}" fill="url(#g)"/>'
    a, b, c, d = P(-.6, -.6), P(nw + .6, -.6), P(nw + .6, 7.6), P(-.6, 7.6)
    s += poly([d, c, (c[0], c[1] + 16), (d[0], d[1] + 16)], t["edge"]) + poly([b, c, (c[0], c[1] + 16), (b[0], b[1] + 16)], t["edge2"]) + poly([a, b, c, d], t["ground"])
    flat = ""
    for w, dd in sorted({l[:2] for lots, _ in plans.values() for l in lots}):
        q = [P(w + .12, dd + .12), P(w + S, dd + .12), P(w + S, dd + S), P(w + .12, dd + S)]
        flat += "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in q) + "z"
    s += f'<path d="{flat}" fill="{t["tile"]}"/>'
    for k, (year, (lots, start)) in enumerate(plans.items()):
        hidden = "" if year == still else " h"
        s += buildings(lots, t, k, hidden) + f'<g class="y{hidden}" style="animation-delay:{k * SLOT}s">{words(year, lots, start, t)}</g>'

    # each building is up for its year's turn and flat for the others; the last ones fall as the next year starts
    at = lambda sec: f"{100 * sec / T:.2f}%"
    css = f"@keyframes rise{{0%{{transform:scaleY(0)}}{at(1.1)}{{transform:scaleY(1.06)}}{at(1.5)},{at(SLOT - 3.6)}{{transform:scaleY(1)}}{at(SLOT - 2.6)},100%{{transform:scaleY(0)}}}}"
    css += f"@keyframes y{{0%{{opacity:0}}{at(.4)},{at(SLOT - .4)}{{opacity:1}}{at(SLOT)},100%{{opacity:0}}}}"
    css += """@keyframes w{50%{opacity:.35}}@keyframes flag{50%{transform:skewY(9deg) scaleX(.86)}}
"""
    css += f".b{{transform-box:fill-box;transform-origin:50% 100%;animation:rise {T}s cubic-bezier(.3,.7,.3,1) infinite both}}.y{{animation:y {T}s linear infinite both}}"
    css += """.b.h{transform:scaleY(0)}.y.h{opacity:0}
.w{animation:w 6s ease-in-out infinite}.w1{animation-delay:-2s}.w2{animation-delay:-4s}
.flag{transform-box:fill-box;transform-origin:0 50%;animation:flag 1.6s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""
    label = "My contributions as a 3D city, one year after another: " + ", ".join(f"{sum(n for _, n in data):,} in {y}" for y, data in years.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{label}"><style>{css}</style>'
            f'<defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="{t["bg1"]}"/><stop offset="1" stop-color="{t["bg2"]}"/></linearGradient><clipPath id="r"><rect width="{W}" height="{H}" rx="18"/></clipPath></defs>'
            f'<g clip-path="url(#r)" font-family="{FONT}">{s}</g><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="17" fill="none" stroke="{t["line"]}" stroke-width="2"/></svg>')


if __name__ == "__main__":
    USER, OUT = sys.argv[1:3]
    data = counts(years(USER))
    os.makedirs(OUT, exist_ok=True)
    for name, theme in THEMES.items():
        with open(os.path.join(OUT, f"city-{name}.svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(city(data, theme))
    print({y: sum(n for _, n in days) for y, days in data.items()})
