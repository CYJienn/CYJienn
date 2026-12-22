"""Turns my contribution graph into a self-playing space shooter (light + dark SVG).

Usage: python scripts/arcade.py <github-user> <output-dir>
"""
import datetime as dt, math, os, sys

from contrib import days
from pixel import R, px

USER, OUT = sys.argv[1], sys.argv[2]
MONO = "ui-monospace,'Cascadia Mono',Consolas,Menlo,monospace"
W, H, CELL, STEP, X0, Y0, SHIP_Y = 1000, 330, 14, 17, 50, 62, 262
THEMES = {"light": dict(bg="#f4f7fe", line="#c9d6ee", empty="#e3e9f7", lv=["#b3c3ef", "#8ea5e2", "#6680cc", "#e0705f"], ink="#1c2541", sub="#4a5678", ship="#5268b0", trim="#e0564a", glass="#ffd36b", shot="#e0564a", star="#c3cff0"),
          "dark": dict(bg="#0b1029", line="#26325c", empty="#161e40", lv=["#4a61a6", "#7189d0", "#a9bcf5", "#ff9e8f"], ink="#f3f5ff", sub="#b3bddb", ship="#a9bcf5", trim="#ff8f7f", glass="#ffd88a", shot="#ffd88a", star="#5a6ba8")}
SHIP = ["......t......", "......s......", ".....sss.....", ".....sgs.....", "....ssgss....", "..t.sssss.t..", "..sssssssss..", ".sssssssssss.", "ss..sssss..ss"]


def arcade(data, t):
    first = data[0][0]
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    cells = [((d - start).days // 7, (d - start).days % 7, n) for d, n in data]
    peak, total = max(n for *_, n in cells) or 1, sum(c[2] for c in cells)
    targets = sorted((c for c in cells if c[2]), key=lambda c: (c[0], -c[1]))
    fly, shot = .28, min(.3, 42 / max(1, len(targets)))

    # script the battle: when the ship moves, fires and hits
    clock, col, ship, hits = 1.0, 26, [(0, 26), (1.0, 26)], []
    for w, d, n in targets:
        if w != col:
            clock += .1 + abs(w - col) * .035
            col = w
            ship.append((clock, col))
        hits.append((clock, clock + fly, w, d, n))
        clock += shot
        ship.append((clock, col))
    clear = clock + fly
    T = clear + 4.5
    ship += [(clear + 1, col), (clear + 2.6, 26), (T, 26)]
    pc = lambda s: f"{100 * s / T:.2f}%"

    css = "@keyframes ship{" + "".join(f"{pc(s)}{{transform:translateX({c * STEP}px)}}" for s, c in ship) + "}"
    css += f"@keyframes shot{{0%{{opacity:1;transform:translateY(0)}}{pc(fly)}{{opacity:1;transform:translateY(var(--d))}}{pc(fly + .01)},100%{{opacity:0;transform:translateY(var(--d))}}}}"
    css += f"@keyframes pop{{0%{{opacity:1;transform:scale(.3)}}{pc(.35)}{{opacity:0;transform:scale(1.5)}}100%{{opacity:0}}}}"
    css += f"@keyframes over{{0%,{pc(clear + .3)}{{opacity:0;transform:scale(.6)}}{pc(clear + .6)},{pc(clear + 3)}{{opacity:1;transform:none}}{pc(clear + 3.4)},100%{{opacity:0}}}}"
    css += "@keyframes tw{50%{opacity:.2}}@keyframes flame{50%{transform:scaleY(.45)}}"
    css += f".ship{{animation:ship {T:.2f}s linear infinite}}.shot{{opacity:0;animation:shot {T:.2f}s linear infinite}}.pop{{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop {T:.2f}s ease-out infinite}}"
    css += f".k{{animation:{T:.2f}s linear infinite}}.over{{opacity:0;transform-box:fill-box;transform-origin:center;animation:over {T:.2f}s infinite}}.s{{animation:tw 4s infinite}}.fl{{transform-box:fill-box;transform-origin:50% 0;animation:flame .25s infinite}}.sc{{opacity:0}}.sc.z{{opacity:1}}"

    s = f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>'
    s += "".join(R((i * 137) % 980 + 8, 200 + (i * 53) % 116, 3, 3, t["star"], f' class="s" style="animation-delay:-{i % 9 * .45:.2f}s"') for i in range(34))
    live = {(w, d) for w, d, _ in targets}
    grid = "".join(f"M{X0 + w * STEP} {Y0 + d * STEP}h{CELL}v{CELL}h-{CELL}z" for w, d, _ in cells)
    s += f'<path d="{grid}" fill="{t["empty"]}"/>'
    refill = clear + 3.4
    for i, (_, hit, w, d, n) in enumerate(hits):
        lv = 3 if n == peak else min(2, int((n / peak) ** .55 * 3.2))
        x, y = X0 + w * STEP, Y0 + d * STEP
        css += f"@keyframes k{i}{{0%,{pc(hit)}{{opacity:1}}{pc(hit + .01)},{pc(refill)}{{opacity:0}}{pc(refill + .6)},100%{{opacity:1}}}}"
        # each contribution day is a tiny invader with two eyes
        s += f'<g class="k" style="animation-name:k{i}"><rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{t["lv"][lv]}"/><path d="M{x + 3} {y + 4}h3v4h-3zM{x + 8} {y + 4}h3v4h-3z" fill="{t["bg"]}"/></g>'
    for fire, hit, w, d, n in hits:
        cx, cy = X0 + w * STEP + CELL / 2, Y0 + d * STEP + CELL / 2
        s += f'<rect class="shot" style="--d:{cy - SHIP_Y + 6:.0f}px;animation-delay:{fire:.2f}s" x="{cx - 2:g}" y="{SHIP_Y - 12}" width="4" height="12" fill="{t["shot"]}"/>'
        burst = "".join(f"M{cx + 13 * math.cos(a) - 2:.0f} {cy + 13 * math.sin(a) - 2:.0f}h4v4h-4z" for a in [math.pi * k / 4 for k in range(8)])
        s += f'<path class="pop" style="animation-delay:{hit:.2f}s" d="{burst}" fill="{t["shot"]}"/>'
    s += f'<g class="ship" style="transform:translateX({26 * STEP}px)"><g transform="translate({X0 + CELL / 2 - 26:g} {SHIP_Y})">{px(SHIP, 4, {"s": t["ship"], "t": t["trim"], "g": t["glass"]})}<path class="fl" d="M20 37h12v8h-4v6h-4v-6h-4z" fill="{t["glass"]}"/></g></g>'

    # the score climbs in steps and ends on the real total
    marks = [(0, 0)] if hits else [(0, total)]
    run, every = 0, max(1, math.ceil(len(hits) / 24))
    for i, (_, hit, *_, n) in enumerate(hits, 1):
        run += n
        if i % every == 0 or i == len(hits):
            marks.append((hit, run))
    for i, (at, v) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else T
        off = f"{pc(end)},100%{{opacity:0}}" if end < T else ""
        on = f"0%,{pc(max(0, at - .01))}{{opacity:0}}" if at else ""
        keep = f"{pc(at)},{pc(end - .01)}{{opacity:1}}" if end < T else f"{pc(at)},100%{{opacity:1}}"
        css += f"@keyframes n{i}{{{on}{keep}{off}}}"
        s += f'<text class="k sc{" z" if i == len(marks) - 1 else ""}" style="animation-name:n{i}" x="{X0}" y="40" font-size="24" font-weight="700" fill="{t["ink"]}">SCORE {v:05d}</text>'
    s += f'<text x="{W - X0}" y="40" font-size="20" text-anchor="end" fill="{t["sub"]}">BEST DAY {peak:03d}</text>'
    s += f'<g class="over"><rect x="330" y="96" width="340" height="62" rx="8" fill="{t["ink"]}"/><text x="500" y="137" text-anchor="middle" font-size="30" font-weight="700" fill="{t["bg"]}">YEAR CLEARED!</text></g>'
    css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="A pixel spaceship shooting down my {total:,} contributions from the last year"><style>{css}</style>'
            f'<clipPath id="r"><rect width="{W}" height="{H}" rx="16"/></clipPath><g clip-path="url(#r)" font-family="{MONO}">{s}</g><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="15" fill="none" stroke="{t["line"]}" stroke-width="2"/></svg>'), T


if __name__ == "__main__":
    data = days(USER)
    os.makedirs(OUT, exist_ok=True)
    for name, theme in THEMES.items():
        svg, T = arcade(data, theme)
        with open(os.path.join(OUT, f"arcade-{name}.svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
    print(f"one round lasts {T:.0f}s")
