"""Turns my contribution graph into a self-playing space shooter with one round per year (light + dark SVG).

Usage: python scripts/arcade.py <github-user> <output-dir>
"""
import math, os, sys

from city import lay
from contrib import counts, today, years
from pixel import R, px

MONO = "ui-monospace,'Cascadia Mono',Consolas,Menlo,monospace"
W, H, CELL, STEP, X0, Y0, SHIP_Y = 1000, 330, 14, 17, 50, 62, 262
THEMES = {"light": dict(bg="#f4f7fe", line="#c9d6ee", empty="#e3e9f7", lv=["#b3c3ef", "#8ea5e2", "#6680cc", "#e0705f"], ink="#1c2541", sub="#4a5678", ship="#5268b0", trim="#e0564a", glass="#ffd36b", shot="#e0564a", star="#c3cff0"),
          "dark": dict(bg="#0b1029", line="#26325c", empty="#161e40", lv=["#4a61a6", "#7189d0", "#a9bcf5", "#ff9e8f"], ink="#f3f5ff", sub="#b3bddb", ship="#a9bcf5", trim="#ff8f7f", glass="#ffd88a", shot="#ffd88a", star="#5a6ba8")}
FLY = .28  # seconds a shot is in the air
SHIP = ["......t......", "......s......", ".....sss.....", ".....sgs.....", "....ssgss....", "..t.sssss.t..", "..sssssssss..", ".sssssssssss.", "ss..sssss..ss"]


def battle(cells, begin):
    """script one year: when the ship moves, fires and hits, in seconds from the start of the picture"""
    targets = sorted((c for c in cells if c[2]), key=lambda c: (c[0], -c[1]))
    shot = min(.3, 42 / max(1, len(targets)))
    clock, col, hits = begin + 1.0, 26, []
    ship = [(begin, 26), (clock, 26)]
    for w, d, n in targets:
        if w != col:
            clock += .1 + abs(w - col) * .035
            col = w
            ship.append((clock, col))
        hits.append((clock, clock + FLY, w, d, n))
        clock += shot
        ship.append((clock, col))
    clear = clock + FLY
    end = clear + 4.5
    return dict(begin=begin, hits=hits, clear=clear, end=end, ship=ship + [(clear + 1, col), (clear + 2.6, 26), (end, 26)])


def arcade(years, t):
    """years: {year: [(date, count)]}, played in order, over and over"""
    plans, T = {}, 0
    for y, data in years.items():
        cells = lay(data)[0]
        plans[y] = cells, battle(cells, T)
        T = plans[y][1]["end"]
    still = max(years, key=lambda y: sum(n for _, n in years[y]))  # the one to show when nothing may move
    pc = lambda s: f"{100 * s / T:.3f}%"  # fine enough to keep moments .01 s apart from merging

    css = "@keyframes ship{" + "".join(f"{pc(s)}{{transform:translateX({c * STEP}px)}}" for _, b in plans.values() for s, c in b["ship"]) + "}"
    css += f"@keyframes shot{{0%{{opacity:1;transform:translateY(0)}}{pc(FLY)}{{opacity:1;transform:translateY(var(--d))}}{pc(FLY + .01)},100%{{opacity:0;transform:translateY(var(--d))}}}}"
    css += f"@keyframes pop{{0%{{opacity:1;transform:scale(.3)}}{pc(.35)}{{opacity:0;transform:scale(1.5)}}100%{{opacity:0}}}}"
    css += "@keyframes tw{50%{opacity:.2}}@keyframes flame{50%{transform:scaleY(.45)}}"
    css += f".ship{{animation:ship {T:.2f}s linear infinite}}.shot{{opacity:0;animation:shot {T:.2f}s linear infinite}}.pop{{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop {T:.2f}s ease-out infinite}}"
    css += f".k{{animation:{T:.2f}s linear infinite}}.over{{opacity:0;transform-box:fill-box;transform-origin:center;animation:{T:.2f}s infinite}}.s{{animation:tw 4s infinite}}.fl{{transform-box:fill-box;transform-origin:50% 0;animation:flame .25s infinite}}.sc,.h{{opacity:0}}.sc.z{{opacity:1}}"

    s = f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>'
    s += "".join(R((i * 137) % 980 + 8, 200 + (i * 53) % 116, 3, 3, t["star"], f' class="s" style="animation-delay:-{i % 9 * .45:.2f}s"') for i in range(34))
    grid = "".join(f"M{X0 + w * STEP} {Y0 + d * STEP}h{CELL}v{CELL}h-{CELL}z" for w, d in sorted({c[:2] for cells, _ in plans.values() for c in cells}))
    s += f'<path d="{grid}" fill="{t["empty"]}"/>'
    shots = banners = ""
    for year, (cells, b) in plans.items():
        begin, end, hits, clear = b["begin"], b["end"], b["hits"], b["clear"]
        peak = max(n for *_, n in cells)
        # a year's invaders and score are only there during its own round
        css += f"@keyframes y{year}{{0%,{pc(begin)}{{opacity:0}}{pc(begin + .5)},{pc(end - .5)}{{opacity:1}}{pc(end)},100%{{opacity:0}}}}"
        s += f'<g class="k{"" if year == still else " h"}" style="animation-name:y{year}">'
        for i, (_, hit, w, d, n) in enumerate(hits):
            lv = 3 if n == peak else min(2, int((n / peak) ** .55 * 3.2))
            x, y = X0 + w * STEP, Y0 + d * STEP
            css += f"@keyframes k{year}_{i}{{0%,{pc(hit)}{{opacity:1}}{pc(hit + .01)},100%{{opacity:0}}}}"
            # each contribution day is a tiny invader with two eyes
            s += f'<g class="k" style="animation-name:k{year}_{i}"><rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{t["lv"][lv]}"/><path d="M{x + 3} {y + 4}h3v4h-3zM{x + 8} {y + 4}h3v4h-3z" fill="{t["bg"]}"/></g>'
        for fire, hit, w, d, n in hits:
            cx, cy = X0 + w * STEP + CELL / 2, Y0 + d * STEP + CELL / 2
            shots += f'<rect class="shot" style="--d:{cy - SHIP_Y + 6:.0f}px;animation-delay:{fire:.2f}s" x="{cx - 2:g}" y="{SHIP_Y - 12}" width="4" height="12" fill="{t["shot"]}"/>'
            burst = "".join(f"M{cx + 13 * math.cos(a) - 2:.0f} {cy + 13 * math.sin(a) - 2:.0f}h4v4h-4z" for a in [math.pi * k / 4 for k in range(8)])
            shots += f'<path class="pop" style="animation-delay:{hit:.2f}s" d="{burst}" fill="{t["shot"]}"/>'

        # the score climbs in steps and ends on the real total
        marks, run, every = [(0, 0)], 0, max(1, math.ceil(len(hits) / 24))
        for i, (_, hit, *_, n) in enumerate(hits, 1):
            run += n
            if i % every == 0 or i == len(hits):
                marks.append((hit, run))
        for i, (at, v) in enumerate(marks):
            stop = marks[i + 1][0] if i + 1 < len(marks) else T
            off = f"{pc(stop)},100%{{opacity:0}}" if stop < T else ""
            on = f"0%,{pc(at - .01)}{{opacity:0}}" if at else ""
            keep = f"{pc(at)},{pc(stop - .01)}{{opacity:1}}" if stop < T else f"{pc(at)},100%{{opacity:1}}"
            css += f"@keyframes n{year}_{i}{{{on}{keep}{off}}}"
            s += f'<text class="k sc{" z" if i == len(marks) - 1 else ""}" style="animation-name:n{year}_{i}" x="{X0}" y="40" font-size="24" font-weight="700" fill="{t["ink"]}">SCORE {v:05d}</text>'
        s += f'<text x="{W / 2:g}" y="42" font-size="30" font-weight="700" text-anchor="middle" fill="{t["trim"]}">{year}</text>'
        s += f'<text x="{W - X0}" y="40" font-size="20" text-anchor="end" fill="{t["sub"]}">BEST DAY {peak:03d}</text></g>'

        css += f"@keyframes o{year}{{0%,{pc(clear + .3)}{{opacity:0;transform:scale(.6)}}{pc(clear + .6)},{pc(clear + 3)}{{opacity:1;transform:none}}{pc(clear + 3.4)},100%{{opacity:0}}}}"
        text = f"{year} CLEARED!" if year < today().year else "SO FAR, SO GOOD!" if hits else "GET READY!"
        banners += f'<g class="over" style="animation-name:o{year}"><rect x="330" y="96" width="340" height="62" rx="8" fill="{t["ink"]}"/><text x="500" y="137" text-anchor="middle" font-size="30" font-weight="700" fill="{t["bg"]}">{text}</text></g>'
    s += shots + f'<g class="ship" style="transform:translateX({26 * STEP}px)"><g transform="translate({X0 + CELL / 2 - 26:g} {SHIP_Y})">{px(SHIP, 4, {"s": t["ship"], "t": t["trim"], "g": t["glass"]})}<path class="fl" d="M20 37h12v8h-4v6h-4v-6h-4z" fill="{t["glass"]}"/></g></g>' + banners
    css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    label = "A pixel spaceship shooting down my contributions, one year after another: " + ", ".join(f"{sum(n for _, n in data):,} in {y}" for y, data in years.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{label}"><style>{css}</style>'
            f'<clipPath id="r"><rect width="{W}" height="{H}" rx="16"/></clipPath><g clip-path="url(#r)" font-family="{MONO}">{s}</g><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="15" fill="none" stroke="{t["line"]}" stroke-width="2"/></svg>'), T


if __name__ == "__main__":
    USER, OUT = sys.argv[1:3]
    data = counts(years(USER))
    os.makedirs(OUT, exist_ok=True)
    for name, theme in THEMES.items():
        svg, T = arcade(data, theme)
        with open(os.path.join(OUT, f"arcade-{name}.svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
    print(f"all rounds last {T:.0f}s")
