"""Draws the moving Connect Four board on my profile (light + dark SVG). It links to the real game in docs/.

Usage: python scripts/connect4.py <output-dir>
"""
import os, sys

from pet import BODY, HEAD, PAL
from pixel import FACE, R, SANS, px

W, H, X, Y, S = 1000, 380, 40, 36, 54  # picture size, board corner, cell size
MOVES = [4,2,2,2,2,4,4,4,3,3,6,5,5,3,3]  # red and yellow in turn; red wins with the last one
STEP, T = .85, 17
THEMES = {"light": dict(bg1="#eaf2fd", bg2="#fdf1e6", ink="#1c2541", sub="#4a5678", line="#c9d6ee", board="#5268b0", edge="#3f5293", hole="#eef3fd"),
          "dark": dict(bg1="#0d1330", bg2="#2b2850", ink="#f3f5ff", sub="#b3bddb", line="#26325c", board="#34457c", edge="#26325c", hole="#10173a")}
E = "#7ff0c8"
pc = lambda s: f"{100 * s / T:.2f}%"


def play():
    """Replays MOVES and returns [(col, row, player)] and the winning line; stops if the script is not a real game."""
    grid, out = {}, []
    for n, c in enumerate(MOVES):
        r = sum((c, y) in grid for y in range(6))
        assert r < 6, "column is full"
        grid[c, r] = n % 2
        out.append((c, r, n % 2))
        for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1)):
            for k in range(4):
                line = [(c + (i - k) * dc, r + (i - k) * dr) for i in range(4)]
                if all(grid.get(q) == n % 2 for q in line):
                    assert n == len(MOVES) - 1 and n % 2 == 0, f"game ended early at move {n + 1}"
                    return out, line
    raise AssertionError("nobody won")


def board(t):
    moves, line = play()
    mid = lambda c, r: (X + S * c + S // 2, Y + S * (5 - r) + S // 2)
    done = .6 + STEP * len(moves)
    css = f"""@keyframes ring{{0%,{pc(done)}{{opacity:0}}{pc(done + .2)}{{opacity:1}}{pc(done + .6)}{{opacity:.2}}{pc(done + 1)}{{opacity:1}}{pc(done + 1.4)}{{opacity:.2}}{pc(done + 1.8)},{pc(T - 1.4)}{{opacity:1}}{pc(T - 1.2)},100%{{opacity:0}}}}
@keyframes cheer{{0%,{pc(done)}{{opacity:0;transform:scale(.7)}}{pc(done + .3)},{pc(T - 1.4)}{{opacity:1;transform:none}}{pc(T - 1.1)},100%{{opacity:0}}}}
@keyframes nod{{0%,100%{{transform:rotate(-4deg)}}50%{{transform:rotate(4deg)}}}}@keyframes breathe{{50%{{transform:translateY(4px)}}}}@keyframes blink{{0%,93%,100%{{transform:none}}96%{{transform:scaleY(.1)}}}}@keyframes go{{50%{{transform:translateY(-5px)}}}}@keyframes tri{{50%{{transform:translateX(5px)}}}}
.d,.r,.ch{{animation:{T}s linear infinite}}.r{{animation-name:ring}}.ch{{opacity:0;transform-box:fill-box;transform-origin:center;animation-name:cheer}}
.bot{{animation:breathe 2.8s ease-in-out infinite}}.head{{transform-origin:0 -76px;animation:nod 3.4s ease-in-out infinite}}.eye{{transform-box:fill-box;transform-origin:center;animation:blink 5s infinite}}.go{{animation:go 1.8s ease-in-out infinite}}.tri{{animation:tri .9s ease-in-out infinite}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    s = R(0, 0, W, H, "url(#g)") + R(X - 8, Y - 8, S * 7 + 16, S * 6 + 16, t["hole"], ' rx="16"')
    for n, (c, r, who) in enumerate(moves):
        x, y = mid(c, r)
        a, up = .6 + STEP * n, Y - 40 - y
        gone = T - 1 + c * .05
        css += (f"@keyframes d{n}{{0%,{pc(a - .05)}{{transform:translateY({up}px);opacity:0}}{pc(a)}{{transform:translateY({up}px);opacity:1;animation-timing-function:cubic-bezier(.5,0,.9,.6)}}{pc(a + .42)}{{transform:none;animation-timing-function:ease-out}}"
                f"{pc(a + .54)}{{transform:translateY(-9px);animation-timing-function:ease-in}}{pc(a + .66)},{pc(gone)}{{transform:none;opacity:1;animation-timing-function:ease-in}}{pc(gone + .5)}{{transform:translateY(380px);opacity:1}}{pc(gone + .51)},100%{{transform:translateY(380px);opacity:0}}}}")
        col, rim = (("#e0564a", "#b83f35"), ("#ffc44d", "#d99a22"))[who]
        face = "".join(R(x - 7.5 + k * 3, y - 7.5 + q * 3, 3, 3, "#8a5a10") for q in range(5) for k in range(5) if FACE[q][k] == "X") if who else ""
        s += f'<g class="d" style="animation-name:d{n}"><circle cx="{x}" cy="{y}" r="22" fill="{col}"/><circle cx="{x}" cy="{y}" r="16.5" fill="none" stroke="{rim}" stroke-width="3"/>{face}</g>'
    holes = "".join(f"M{x - 21} {y}a21 21 0 1 0 42 0a21 21 0 1 0 -42 0z" for x, y in (mid(c, r) for c in range(7) for r in range(6)))
    x0, y0, w, h = X - 10, Y - 10, S * 7 + 20, S * 6 + 20
    s += f'<path fill="{t["board"]}" fill-rule="evenodd" d="M{x0 + 16} {y0}h{w - 32}a16 16 0 0 1 16 16v{h - 32}a16 16 0 0 1 -16 16h-{w - 32}a16 16 0 0 1 -16 -16v-{h - 32}a16 16 0 0 1 16 -16z{holes}"/><path d="{holes}" fill="none" stroke="{t["edge"]}" stroke-width="3"/>'
    s += '<g class="r">' + "".join(f'<circle cx="{x}" cy="{y}" r="23" fill="none" stroke="#fff" stroke-width="5"/>' for x, y in (mid(*q) for q in line)) + "</g>"
    # Byte and the invitation
    legs = "".join(R(x, -26, 12, 18, "#5268b0") + R(x - 4, -10, 20, 10, "#3f5293") for x in (-22, 10))
    arms = "".join(R(x, -72, 10, 32, "#5268b0") + R(x - 2, -44, 14, 12, "#e0564a") for x in (-46, 36))
    eyes = f'<g class="eye">{R(-28, -128, 12, 16, E)}{R(8, -128, 12, 16, E)}</g><path d="M-18 -106h4v4h20v-4h4v8h-28z" fill="{E}"/>'
    s += f'<ellipse cx="540" cy="338" rx="58" ry="8" fill="#000" fill-opacity=".16"/><g transform="translate(540 336)"><g class="bot">{legs}{arms}{px(BODY, 8, PAL, -36, -72)}<g class="head">{px(HEAD, 8, PAL, -52, -164)}{R(-36, -132, 72, 40, "#1c2541")}{eyes}</g></g></g>'
    s += f'<g class="ch"><rect x="476" y="52" width="148" height="48" rx="14" fill="{t["ink"]}"/><path d="M526 98h22l-11 16z" fill="{t["ink"]}"/><text x="550" y="84" text-anchor="middle" font-size="22" font-weight="700" fill="{t["bg1"]}">Good game!</text></g>'
    s += f'<text x="650" y="128" font-size="38" font-weight="700" fill="{t["ink"]}">Play Connect Four</text><text x="650" y="170" font-size="38" font-weight="700" fill="{t["ink"]}">with Byte</text><text x="650" y="208" font-size="21" fill="{t["sub"]}">No sign-in, and Byte replies fast.</text>'
    s += f'<g class="go"><rect x="650" y="238" width="230" height="66" rx="16" fill="#b83f35"/><rect x="650" y="238" width="230" height="59" rx="16" fill="#c94a3f"/><path class="tri" d="M680 254l22 13.500l-22 13.500z" fill="#fff"/><text x="718" y="277" font-size="27" font-weight="700" fill="#fff">Play now</text></g>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Play Connect Four with Byte"><style>{css}</style><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="{t["bg1"]}"/><stop offset="1" stop-color="{t["bg2"]}"/></linearGradient>'
            f'<clipPath id="r"><rect width="{W}" height="{H}" rx="16"/></clipPath></defs><g clip-path="url(#r)" font-family="{SANS}">{s}</g><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="15" fill="none" stroke="{t["line"]}" stroke-width="2"/></svg>')


if __name__ == "__main__":
    for name, theme in THEMES.items():
        with open(os.path.join(sys.argv[1], f"connect4-{name}.svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(board(theme))
