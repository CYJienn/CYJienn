"""Draws Byte running through town and squashing bugs (light + dark SVG). Plays by itself.

Usage: python scripts/runner.py <output-dir>
"""
import math, os, sys

from pet import BODY, HEAD, PAL
from pixel import CLOUD, CLOUD2, DAY, NIGHT, PALM, R, px, skyline

W, H, GROUND = 1000, 300, 240
SPEED, T = 300, 12  # world pixels per second, seconds per loop
LOOP, ME = SPEED * T, 230  # length of the world, where Byte runs
MONO = "ui-monospace,'Cascadia Mono',Consolas,Menlo,monospace"
BUG = ["..k....k..", "...k..k...", "..rrrrrr..", ".rrkrrkrr.", "krrrrrrrrk", ".rrkrrkrr.", "k.rrrrrr.k", "..k....k.."]
CUP = ["..w..w....", ".w..w.....", "..........", "cccccccc..", "cbbbbbbccc", "cccccccc.c", "ccccccccc.", ".cccccc..."]
BUGS = [900, 1560, 2420, 3130]
COINS = [560, 620, 680, 1180, 1240, 1300, 1850, 1910, 1970, 2690, 2750, 2810, 3400, 3460]
COFFEE = 2130
THEMES = {"light": dict(P=DAY, night=False, sky=["#bfe0f5", "#cfe7f6", "#dfeef4", "#eef1ea"], cloud="#ffffff", ink="#1c2541", line="#c9d6ee", brick="#c98a62", brick2="#b57751", grass="#5c9a76", leg="#5268b0", foot="#3f5293"),
          "dark": dict(P=NIGHT, night=True, sky=["#0d1330", "#141d40", "#1b264f", "#26346a"], cloud="#2c3a6b", ink="#f3f5ff", line="#26325c", brick="#4a3a58", brick2="#3b2e49", grass="#2f6157", leg="#5268b0", foot="#3f5293")}
pc = lambda s: f"{100 * s / T:.2f}%"
hit = lambda x: (x - ME) / SPEED


def land(base, amp, k, col):
    """Hills that repeat exactly every 1200px, so the scrolling has no seam."""
    d, last = f"M0 {H}", None
    for c in range(400):
        a = 2 * math.pi * k * c / 200
        y = base - round(amp * (math.sin(a) + .45 * math.sin(2 * a + 1))) * 6
        if y != last:
            d += f"V{y}" if last is None else f"H{c * 6}V{y}"
            last = y
    return f'<path fill="{col}" d="{d}H2400V{H}z"/>'


def runner(t):
    P = t["P"]
    css = f"""@keyframes world{{to{{transform:translateX(-{LOOP}px)}}}}@keyframes tile{{to{{transform:translateX(-1200px)}}}}@keyframes brick{{to{{transform:translateX(-60px)}}}}
@keyframes legs{{0%,100%{{transform:rotate(38deg)}}50%{{transform:rotate(-38deg)}}}}@keyframes bounce{{50%{{transform:translateY(-4px)}}}}@keyframes walk{{50%{{transform:translateY(-3px) rotate(3deg)}}}}
@keyframes spin{{50%{{transform:scaleX(.25)}}}}@keyframes tw{{50%{{opacity:.2}}}}@keyframes win{{50%{{opacity:.55}}}}@keyframes dust{{0%{{opacity:.7;transform:none}}100%{{opacity:0;transform:translate(-34px,-8px) scale(1.5)}}}}
.world{{animation:world {T}s linear infinite}}.far{{animation:tile 72s linear infinite}}.mid{{animation:tile 36s linear infinite}}.sky{{animation:tile 150s linear infinite}}.brick{{animation:brick .2s linear infinite}}
.leg{{animation:legs .36s ease-in-out infinite}}.l1{{animation-delay:-.18s}}.body{{animation:bounce .18s ease-in-out infinite}}.jump,.k{{animation:{T}s linear infinite}}.jump{{animation-name:jump}}
.bug{{transform-box:fill-box;transform-origin:50% 100%;animation:walk .3s infinite}}.sq{{transform-box:fill-box;transform-origin:50% 100%}}.coin{{transform-box:fill-box;transform-origin:center;animation:spin 1s ease-in-out infinite}}
.s{{animation:tw 5s ease-in-out infinite}}.w{{animation:win 9s ease-in-out infinite}}.dust{{transform-box:fill-box;transform-origin:center;animation:dust .5s ease-out infinite}}.d1{{animation-delay:-.25s}}.pop,.boost{{opacity:0}}
"""
    # Byte jumps so that it lands on every bug
    j = "0%{transform:translateY(0)}"
    for x in BUGS:
        h = hit(x)
        j += f"{pc(h - .62)}{{transform:translateY(0);animation-timing-function:cubic-bezier(.2,.7,.4,1)}}{pc(h - .28)}{{transform:translateY(-118px);animation-timing-function:cubic-bezier(.6,0,.8,.3)}}"
        j += f"{pc(h)}{{transform:translateY(-34px);animation-timing-function:cubic-bezier(.2,.7,.4,1)}}{pc(h + .22)}{{transform:translateY(-74px);animation-timing-function:cubic-bezier(.6,0,.8,.3)}}{pc(h + .48)}{{transform:translateY(0)}}"
    css += f"@keyframes jump{{{j}100%{{transform:translateY(0)}}}}"

    s = "".join(R(0, i * 60, W, H - i * 60, c) for i, c in enumerate(t["sky"]))
    if t["night"]:
        s += "".join(R((i * 173) % 990, (i * 47) % 120 + 6, 3, 3, "#dfe6ff", f' class="s" style="animation-delay:-{i % 9 * .5:.1f}s"') for i in range(40))
    clouds = "".join(px(r, u, {"#": t["cloud"]}, x, y) for r, u, x, y in ((CLOUD, 7, 120, 52), (CLOUD2, 7, 520, 26), (CLOUD, 5, 900, 70)))
    s += f'<g class="sky" opacity=".8">{clouds}<g transform="translate(1200)">{clouds}</g></g>'
    town = skyline(P, 6, 1200, 246, t["night"])
    s += f'<g class="far" opacity=".75">{town}<g transform="translate(1200)">{town}</g><g transform="translate(-560)">{town}</g><g transform="translate(640)">{town}</g></g>'
    palms = "".join(px(PALM, u, P, x, y) for u, x, y in ((6, 90, 156), (8, 470, 128), (6, 860, 156)))
    s += f'<g class="mid">{land(216, 2.2, 3, P["h1"])}{palms}<g transform="translate(1200)">{palms}</g>{land(234, 1.4, 5, P["h2"])}</g>'
    s += R(0, GROUND, W, 60, t["brick"]) + '<g class="brick">' + "".join(R(x, GROUND + 14 + r * 16, 56, 12, t["brick2"]) for r in range(3) for x in range(-30 * (r % 2), W + 90, 60)) + "</g>" + R(0, GROUND, W, 10, t["grass"])

    world, n = "", 0
    def add(x, draw, gone):
        """Places a thing in the world; a second copy one loop later hides the seam."""
        nonlocal world, css, n
        n += 1
        css += f"@keyframes g{n}{{{gone}}}"
        world += f'<g transform="translate({x})"><g class="k{" sq" if draw.startswith("<g class=" + chr(34) + "bug") else ""}" style="animation-name:g{n}">{draw}</g></g>'
        if x < W + 200:
            world += f'<g transform="translate({x + LOOP})">{draw}</g>'
    bug = f'<g class="bug">{px(BUG, 5, {"r": "#e0564a", "k": "#5a1f1a" if not t["night"] else "#ffb3a6"}, -25, GROUND - 40)}</g>'
    coin = lambda y: f'<g class="coin">{R(-9, y - 11, 18, 22, "#ffc44d", chr(32) + "rx=" + chr(34) + "5" + chr(34))}{R(-3, y - 6, 6, 12, "#d99a22")}</g>'
    for i, x in enumerate(BUGS):
        h = hit(x)
        add(x, bug, f"0%,{pc(h)}{{transform:none;opacity:1}}{pc(h + .06)}{{transform:scaleY(.15);opacity:1}}{pc(h + .4)}{{transform:scaleY(.15);opacity:1}}{pc(h + .5)},100%{{transform:scaleY(.15);opacity:0}}")
        css += f"@keyframes p{i}{{0%,{pc(h)}{{opacity:0;transform:translateY(0)}}{pc(h + .05)}{{opacity:1}}{pc(h + .7)}{{opacity:1;transform:translateY(-34px)}}{pc(h + .9)},100%{{opacity:0;transform:translateY(-40px)}}}}"
        s += f'<text class="k pop" style="animation-name:p{i}" x="{ME + 62}" y="{GROUND - 74}" font-size="24" font-weight="700" fill="{t["ink"]}" stroke="{t["sky"][1]}" stroke-width="6" stroke-linejoin="round" paint-order="stroke">bug fixed!</text>'
    for x in COINS:
        y = GROUND - 40
        add(x, coin(y), f"0%,{pc(hit(x) - .03)}{{opacity:1;transform:none}}{pc(hit(x) + .12)},100%{{opacity:0;transform:translateY(-46px)}}")
    add(COFFEE, px(CUP, 5, {"c": "#f7f3ee", "b": "#8a5a3a", "w": "#c9d2e6"}, -25, GROUND - 48), f"0%,{pc(hit(COFFEE) - .03)}{{opacity:1}}{pc(hit(COFFEE))},100%{{opacity:0}}")
    s += f'<g class="world">{world}</g>'

    c = hit(COFFEE)
    css += f"@keyframes boost{{0%,{pc(c)}{{opacity:0}}{pc(c + .1)},{pc(c + 1.6)}{{opacity:1}}{pc(c + 1.9)},100%{{opacity:0}}}}@keyframes yum{{0%,{pc(c)}{{opacity:0;transform:none}}{pc(c + .05)}{{opacity:1}}{pc(c + .9)}{{opacity:1;transform:translateY(-30px)}}{pc(c + 1.1)},100%{{opacity:0;transform:translateY(-34px)}}}}"
    s += f'<text class="k pop" style="animation-name:yum" x="{ME + 62}" y="{GROUND - 74}" font-size="24" font-weight="700" fill="{t["ink"]}" stroke="{t["sky"][1]}" stroke-width="6" stroke-linejoin="round" paint-order="stroke">coffee!</text>'
    # Byte itself: the same robot as in the room above, now with running legs
    css += ".leg{transform-origin:0 -28px}.arm{transform-origin:0 -66px;animation:legs .36s ease-in-out -.18s infinite}"
    streaks = "".join(R(-150 + i * 14, -126 + i * 34, 74, 6, "#ffc44d") for i in range(4))
    legs = "".join(f'<g class="leg l{i}">{R(-7, -30, 14, 24, t["leg"])}{R(-9, -10, 24, 10, t["foot"])}</g>' for i in (0, 1))
    robot = (f'<g class="k boost" style="animation-name:boost">{streaks}</g>{legs}<g class="body">{px(BODY, 8, PAL, -36, -76)}{R(-62, -80, 30, 10, "#ffc44d")}{R(-34, -82, 68, 10, "#ffc44d")}'
             f'{px(HEAD, 8, PAL, -52, -168)}{R(-36, -136, 72, 40, "#1c2541")}{R(-8, -130, 11, 15, "#7ff0c8")}{R(20, -130, 11, 15, "#7ff0c8")}{R(0, -108, 22, 6, "#7ff0c8")}<g class="arm">{R(-5, -70, 11, 30, "#5268b0")}{R(-7, -44, 15, 13, "#e0564a")}</g></g>')
    s += f'<g class="dust">{R(ME - 48, GROUND - 10, 9, 9, "#ffffff", " opacity=" + chr(34) + ".7" + chr(34))}</g><g class="dust d1">{R(ME - 40, GROUND - 14, 7, 7, "#ffffff", " opacity=" + chr(34) + ".7" + chr(34))}</g>'
    s += f'<g class="jump"><g transform="translate({ME} {GROUND + 2}) scale(.56)">{robot}</g></g>'

    # counters
    def counter(x, label, times, name):
        nonlocal css
        out, marks = "", [0] + times
        for i, at in enumerate(marks):
            end = marks[i + 1] if i + 1 < len(marks) else T
            keep = (f"0%,{pc(at - .01)}{{opacity:0}}" if at else "") + f"{pc(at)},{pc(end - .01) if end < T else '100%'}{{opacity:1}}" + (f"{pc(end)},100%{{opacity:0}}" if end < T else "")
            css += f"@keyframes {name}{i}{{{keep}}}"
            out += f'<text class="k" style="animation-name:{name}{i};opacity:{int(end == T)}" x="{x}" y="38" font-size="22" font-weight="700" fill="{t["ink"]}">{label} {i:02d}</text>'
        return out
    s += counter(32, "BUGS FIXED", [hit(x) for x in BUGS], "b") + counter(230, "COINS", [hit(x) for x in COINS], "c")
    css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Byte the robot running through town, squashing bugs and collecting coins"><style>{css}</style><clipPath id="r"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
            f'<g clip-path="url(#r)" font-family="{MONO}">{s}</g><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="15" fill="none" stroke="{t["line"]}" stroke-width="2"/></svg>')


for name, theme in THEMES.items():
    with open(os.path.join(sys.argv[1], f"runner-{name}.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(runner(theme))
