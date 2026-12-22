"""Draws my tools as planets in a small 3D solar system (light + dark SVG).

Usage: python scripts/solar.py <output-dir> <folder with simple-icons SVGs>
Logos: simple-icons.org (CC0). Standard library only.
"""
import math, os, random, re, sys

from pixel import FACE, R, SANS

OUT, ICONS = sys.argv[1], sys.argv[2]
W, H, CX, CY, TILT = 1000, 480, 500, 214, .40
ORBITS = [(175, 22, [("Python", "python", "#3776AB"), ("React", "react", "#137a94")]),
          (305, 36, [("TypeScript", "typescript", "#3178C6"), ("FastAPI", "fastapi", "#00796B"), ("Android", "android", "#2E7D32")]),
          (430, 54, [("Next.js", "nextdotjs", "#3a3f55"), ("Java", "openjdk", "#B45309"), ("Supabase", "supabase", "#1F7A54")])]
THEMES = {"light": dict(bg1="#eaf2fd", bg2="#fdf1e6", ink="#1c2541", ring="#aebfe4", star="#b9c7ea", line="#c9d6ee"),
          "dark": dict(bg1="#0d1330", bg2="#2b2850", ink="#f3f5ff", ring="#46548a", star="#dfe6ff", line="#26325c")}
N = 40


def at(rx, k):
    a = 2 * math.pi * k
    return CX + rx * math.cos(a), CY + rx * TILT * math.sin(a), .88 + .24 * math.sin(a)


def solar(t):
    css = """@keyframes front{0%,49.9%{opacity:1}50%,99.9%{opacity:0}100%{opacity:1}}@keyframes back{0%,49.9%{opacity:0}50%,99.9%{opacity:1}100%{opacity:0}}
@keyframes tw{50%{opacity:.15}}@keyframes glow{50%{transform:scale(1.12);opacity:.5}}@keyframes blink{0%,93%,100%{transform:scaleY(1)}95.5%,97%{transform:scaleY(.12)}}
.f,.b{animation:front linear infinite}.b{animation-name:back}.m{animation:linear infinite}.s{animation:tw 5s ease-in-out infinite}
.glow{opacity:.3;transform-box:fill-box;transform-origin:center;animation:glow 6s ease-in-out infinite}.eye{transform-box:fill-box;transform-origin:center;animation:blink 6s infinite}"""
    rings, halves = "", {"b": "", "f": ""}
    for o, (rx, dur, planets) in enumerate(ORBITS):
        css += f"@keyframes o{o}{{" + "".join(f"{100 * i / N:g}%{{transform:translate({x:.1f}px,{y:.1f}px) scale({z:.3f})}}" for i in range(N + 1) for x, y, z in [at(rx, i / N)]) + "}"
        rings += f'<ellipse cx="{CX}" cy="{CY}" rx="{rx}" ry="{rx * TILT:.0f}" fill="none" stroke="{t["ring"]}" stroke-width="2" stroke-dasharray="3 9" stroke-linecap="round"/>'
        for j, (name, icon, col) in enumerate(planets):
            k = (j / len(planets) + o * .13) % 1
            x, y, z = at(rx, k)
            d = re.search(r'<path d="([^"]+)"', open(f"{ICONS}/{icon}.svg", encoding="utf-8").read())[1]
            time = f"animation-duration:{dur}s;animation-delay:-{dur * k:.2f}s"
            for half in "bf":
                shown = (half == "f") == (k < .5)
                g = (f'<circle r="34" fill="{col}"/><path d="M-22 -20a30 30 0 0 1 30 -11" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="4" stroke-linecap="round"/>'
                     f'<path transform="translate(-17 -17) scale(1.42)" d="{d}" fill="#fff"/><text y="58" text-anchor="middle" font-size="22" font-weight="600" fill="{t["ink"]}">{name}</text>')
                item = f'<g class="{half}" style="{time};opacity:{int(shown)}"><g class="m" style="{time};animation-name:o{o};transform:translate({x:.1f}px,{y:.1f}px) scale({z:.3f})">{g}</g></g>'
                halves[half] = item + halves[half] if half == "b" else halves[half] + item
    rnd = random.Random(5)
    stars = "".join(R(rnd.randrange(4, 246) * 4, rnd.randrange(3, 117) * 4, z, z, t["star"], f' class="s" style="animation-delay:-{rnd.random() * 5:.1f}s"') for z in [rnd.choice([3, 3, 5]) for _ in range(60)])
    sun = f'<circle class="glow" cx="{CX}" cy="{CY}" r="82" fill="#ffc44d"/><circle cx="{CX}" cy="{CY}" r="58" fill="#ffd36b"/><circle cx="{CX}" cy="{CY}" r="58" fill="none" stroke="#ffb03a" stroke-width="5"/>'
    for r in range(5):
        for c in range(5):
            if FACE[r][c] == "X":
                sun += R(CX - 33 + c * 14, CY - 33 + r * 14, 11, 11, "#a8541b", ' rx="2"' + (' class="eye"' if r == 2 else ""))
    css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    names = ", ".join(p[0] for o in ORBITS for p in o[2])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Tools in my projects as planets around a smiling sun: {names}"><style>{css}</style>'
            f'<defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="{t["bg1"]}"/><stop offset="1" stop-color="{t["bg2"]}"/></linearGradient><clipPath id="r"><rect width="{W}" height="{H}" rx="16"/></clipPath></defs>'
            f'<g clip-path="url(#r)" font-family="{SANS}"><rect width="{W}" height="{H}" fill="url(#g)"/>{stars}{rings}{halves["b"]}{sun}{halves["f"]}</g>'
            f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="15" fill="none" stroke="{t["line"]}" stroke-width="2"/></svg>')


for name, theme in THEMES.items():
    with open(os.path.join(OUT, f"solar-{name}.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(solar(theme))
