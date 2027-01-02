"""Draws Byte, a pixel robot that lives off my commits (light + dark SVG).

Usage: python scripts/pet.py <github-user> <output-dir> [mood streak]   (the extra values are for testing)
"""
import os, sys

from contrib import so_far, years
from pixel import R, SANS, px

THEMES = {"light": dict(wall="#eaf0fc", wall2="#dfe8fa", floor="#e9d3bd", floor2="#d9bfa5", ink="#1c2541", sub="#4a5678", line="#c9d6ee", bar="#d3ddf3", sky="#bfe0f5", frame="#ffffff", glow=.10),
          "dark": dict(wall="#141b3b", wall2="#1a2349", floor="#3a2f4d", floor2="#2e2540", ink="#f3f5ff", sub="#b3bddb", line="#26325c", bar="#2a3663", sky="#0d1330", frame="#46548a", glow=.20)}
HEAD = ["......y......", "......m......", ".bbbbbbbbbbb.", "bbbbbbbbbbbbb", "bbkkkkkkkkkbb", "ebkkkkkkkkkbe", "ebkkkkkkkkkbe", "ebkkkkkkkkkbe", "bbkkkkkkkkkbb", "bbbbbbbbbbbbb", ".bbbbbbbbbbb."]
BODY = ["..ddddd..", ".bbbbbbb.", "bbbrrrbbb", "bbbrrrbbb", "bbbbbbbbb", ".bbbbbbb."]
PAL = {"b": "#8fa6e6", "d": "#5268b0", "k": "#1c2541", "e": "#e0564a", "m": "#5268b0", "y": "#ffc44d", "r": "#e0564a"}
CROWN = ["y..y..y", "yy.y.yy", "yyyyyyy", "yryyyry"]
PLANT = ["..g...g..", "g.gg.gg.g", ".gg.g.gg.", "..ggggg..", "...ggg...", ".ppppppp.", "..ppppp..", "..ppppp.."]
MOODS = {"dancing": ("Byte is dancing!", "Lots of fresh code to eat"), "happy": ("Byte is happy", "Well fed on fresh code"), "sleepy": ("Byte is getting sleepy", "It could use a commit"), "asleep": ("Byte is asleep", "The next commit wakes it up")}


def state(data):
    counts = [n for _, n in data]
    gap = next((i for i, n in enumerate(reversed(counts)) if n), 99)
    trimmed = counts[:-1] if not counts[-1] else counts  # today may simply not have started yet
    streak = next((i for i, n in enumerate(reversed(trimmed)) if not n), len(trimmed))
    mood = "dancing" if sum(counts[-2:]) >= 5 else "happy" if gap <= 2 else "sleepy" if gap <= 7 else "asleep"
    return mood, streak, sum(counts[-7:])


def pet(mood, streak, week, t, dark):
    level = 1 + (streak >= 3) + (streak >= 7) + (streak >= 14)
    size = [.82, .92, 1, 1][level - 1]
    s = R(0, 0, 1000, 300, t["wall"]) + "".join(R(x, 0, 50, 214, t["wall2"]) for x in range(0, 1000, 100))
    s += R(0, 214, 1000, 86, t["floor"]) + R(0, 214, 1000, 6, t["floor2"]) + "".join(R(x, 246, 90, 4, t["floor2"]) for x in range(30, 1000, 170)) + "".join(R(x, 276, 120, 4, t["floor2"]) for x in range(110, 1000, 210))
    # window, plant, lamp
    s += R(40, 44, 120, 104, t["frame"], ' rx="6"') + R(48, 52, 104, 88, t["sky"]) + R(97, 52, 6, 88, t["frame"]) + R(48, 93, 104, 6, t["frame"])
    s += "".join(R(x, y, 4, 4, "#ffffff") for x, y in ((60, 66), (84, 80), (120, 62), (138, 112), (70, 118))) if dark else R(116, 60, 24, 24, "#ffd36b", ' rx="5"')
    s += px(PLANT, 8, {"g": "#4d9b6e", "p": "#c9705a"}, 60, 158)
    if mood == "dancing":
        for i, c in enumerate(("#ffd36b", "#ff8f86", "#8fd0ff", "#b9f5c8")):
            s += f'<path class="beam" style="animation-delay:-{i * .8:.1f}s" d="M320 0l{-300 + i * 160} 460h150z" fill="{c}" fill-opacity="{t["glow"] * 2}"/>'
        s += '<g class="ball">' + R(300, 14, 40, 40, "#c9d6f7", ' rx="20"') + R(308, 22, 8, 8, "#fff") + R(322, 30, 8, 8, "#fff") + R(312, 40, 8, 6, "#fff") + "</g>" + R(318, 0, 4, 14, t["sub"])
    # the robot, drawn around x=0 with its feet at y=0
    eyes = {"dancing": '<path d="M-26 -118l9 -10l9 10M8 -118l9 -10l9 10" fill="none" stroke="#7ff0c8" stroke-width="6"/><path d="M-10 -106h20v6h-4v4h-12v-4h-4z" fill="#7ff0c8"/>',
            "happy": f'<g class="eye">{R(-24, -128, 12, 16, "#7ff0c8")}{R(12, -128, 12, 16, "#7ff0c8")}</g><path d="M-14 -106h4v4h20v-4h4v8h-28z" fill="#7ff0c8"/>',
            "sleepy": f'{R(-26, -118, 16, 7, "#7ff0c8")}{R(10, -118, 16, 7, "#7ff0c8")}{R(-6, -104, 12, 6, "#7ff0c8")}',
            "asleep": f'{R(-26, -116, 16, 4, "#5fb79b")}{R(10, -116, 16, 4, "#5fb79b")}'}[mood]
    legs = "".join(f'<g class="leg l{i}">{R(x, -26, 12, 18, "#5268b0")}{R(x - 4, -10, 20, 10, "#3f5293")}</g>' for i, x in enumerate((-22, 10)))
    arms = "".join(f'<g class="arm a{i}">{R(x, -72, 10, 32, "#5268b0", chr(32) + "rx=" + chr(34) + "4" + chr(34))}{R(x - 2, -44, 14, 12, "#e0564a", chr(32) + "rx=" + chr(34) + "4" + chr(34))}</g>' for i, x in enumerate((-46, 36)))
    head = f'<g class="head">{px(HEAD, 8, PAL, -52, -164)}{R(-36, -132, 72, 40, "#1c2541")}{eyes}' + (px(CROWN, 7, {"y": "#ffc44d", "r": "#e0564a"}, -24, -178) if level == 4 else "") + "</g>"
    scarf = R(-34, -78, 68, 10, "#ffc44d") + R(14, -72, 12, 24, "#ffc44d") if level >= 3 else ""
    s += f'<ellipse cx="320" cy="272" rx="{62 * size:.0f}" ry="9" fill="#000" fill-opacity=".18"/><g transform="translate(320 270) scale({size})"><g class="bot {mood}">{legs}{arms}{px(BODY, 8, PAL, -36, -72)}{scarf}{head}</g></g>'
    if mood in ("sleepy", "asleep"):
        s += "".join(f'<text class="z" style="animation-delay:{i * 1.2:.1f}s" x="{378 + i * 20}" y="{130 - i * 22}" font-size="{24 + i * 7}" font-weight="700" fill="{t["sub"]}">z</text>' for i in range(3))
    else:
        s += "".join(f'<g class="note" style="animation-delay:-{i * 1.3:.1f}s">{px(["..ww", "..w.", "www.", "ww.."] if i % 2 else [".w.w.", "wwwww", ".www.", "..w.."], 5, {"w": c}, x, y)}</g>' for i, (x, y, c) in enumerate([(212, 130, "#e0564a"), (404, 112, "#ffc44d"), (424, 172, "#4d9b6e")]))
    # words and meters
    title, line = MOODS[mood]
    s += f'<text x="520" y="82" font-size="38" font-weight="700" fill="{t["ink"]}">{title}</text><text x="520" y="116" font-size="22" fill="{t["sub"]}">{line}</text>'
    for i, (label, value, k, c) in enumerate([("Energy", f"{week} contributions this week", min(1, week / 25), "#4d9b6e"), ("Growth", f"level {level} of 4, {streak}-day streak", min(1, streak / 14), "#e0564a")]):
        y = 142 + i * 38
        s += f'<text x="520" y="{y + 15}" font-size="19" font-weight="600" fill="{t["ink"]}">{label}</text>{R(600, y, 130, 18, t["bar"], chr(32) + "rx=" + chr(34) + "4" + chr(34))}'
        s += R(600, y, max(6, round(130 * k)), 18, c, ' rx="4" class="fill"') + f'<text x="744" y="{y + 15}" font-size="17" fill="{t["sub"]}">{value}</text>'
    css = """@keyframes hop{0%,100%{transform:translateY(0) rotate(-4deg)}25%{transform:translateY(-16px) rotate(0)}50%{transform:translateY(0) rotate(4deg)}75%{transform:translateY(-16px) rotate(0)}}
@keyframes breathe{50%{transform:translateY(3px) scaleY(.985)}}@keyframes nod{0%,100%{transform:rotate(0)}60%{transform:rotate(9deg)}70%{transform:rotate(2deg)}}
@keyframes wave{0%,100%{transform:rotate(150deg)}50%{transform:rotate(205deg)}}@keyframes hi{0%,60%,100%{transform:rotate(0)}66%,78%,90%{transform:rotate(-165deg)}72%,84%{transform:rotate(-135deg)}}
@keyframes blink{0%,93%,100%{transform:scaleY(1)}95.5%,97%{transform:scaleY(.12)}}@keyframes beam{0%,100%{transform:rotate(-14deg)}50%{transform:rotate(14deg)}}
@keyframes z{0%{opacity:0;transform:translate(-8px,14px)}30%,60%{opacity:1}100%{opacity:0;transform:translate(10px,-18px)}}@keyframes note{0%{opacity:0;transform:translateY(14px)}35%,60%{opacity:1}100%{opacity:0;transform:translateY(-26px)}}
@keyframes fill{from{transform:scaleX(0)}}@keyframes tw{50%{opacity:.6}}
.bot{transform-origin:0 0}.head{transform-origin:0 -76px}.arm{transform-origin:-41px -68px}.a1{transform-origin:41px -68px}
.dancing{animation:hop 1.3s ease-in-out infinite}.dancing .a0{animation:wave .65s ease-in-out infinite}.dancing .a1{animation:wave .65s ease-in-out -.32s infinite}.dancing .head{animation:nod 1.3s infinite}
.happy{animation:breathe 2.6s ease-in-out infinite}.happy .a1{animation:hi 6s ease-in-out infinite}.eye{transform-box:fill-box;transform-origin:center;animation:blink 5s infinite}
.sleepy{animation:breathe 3.6s ease-in-out infinite}.sleepy .head{animation:nod 4.5s ease-in-out infinite}.asleep{animation:breathe 4.5s ease-in-out infinite}.asleep .head{transform:rotate(10deg)}
.beam{transform-origin:320px 0;animation:beam 5s ease-in-out infinite}.ball{animation:tw 1.6s infinite}.z{opacity:0;animation:z 3.6s infinite}.note{animation:note 3.9s infinite}.fill{transform-box:fill-box;transform-origin:0 50%;animation:fill 1.6s ease-out}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.z{opacity:1}}"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 300" role="img" aria-label="{title.rstrip("!")}. {week} contributions this week, {streak}-day streak."><style>{css}</style><clipPath id="r"><rect width="1000" height="300" rx="16"/></clipPath>'
            f'<g clip-path="url(#r)" font-family="{SANS}">{s}</g><rect x="1" y="1" width="998" height="298" rx="15" fill="none" stroke="{t["line"]}" stroke-width="2"/></svg>')


if __name__ == "__main__":
    user, out = sys.argv[1:3]
    mood, streak, week = (sys.argv[3], int(sys.argv[4]), 9) if len(sys.argv) > 3 else state(so_far(years(user)))
    os.makedirs(out, exist_ok=True)
    for name, theme in THEMES.items():
        with open(os.path.join(out, f"pet-{name}.svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(pet(mood, streak, week, theme, name == "dark"))
    print(mood, "streak", streak, "week", week)
