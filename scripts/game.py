"""Connect Four on my profile: visitors against Byte, my robot.

A move is an issue titled "c4|<column>". Nothing else a visitor writes is used, shown or run.
  python scripts/game.py play  <dir>            read open move issues, update <dir>/state.json and the boards
  python scripts/game.py reply <dir> <commit>   answer and close those issues once the board is published
Standard library only. Needs GH_TOKEN and GITHUB_REPOSITORY.
"""
import json, os, random, re, sys, urllib.request

from pixel import FACE, R, SANS

API = os.environ.get("GITHUB_API_URL", "https://api.github.com")
REPO = os.environ.get("GITHUB_REPOSITORY", "CYJienn/CYJienn")
COLS, ROWS, ME, BOT = 7, 6, "R", "Y"
MOVE = re.compile(r"c4\|([1-7])")
LINES = [[(c + i * dc, r + i * dr) for i in range(4)] for c in range(COLS) for r in range(ROWS) for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1))
         if 0 <= c + 3 * dc < COLS and 0 <= r + 3 * dr < ROWS]
LINES = [[c * ROWS + r for c, r in l] for l in LINES]  # board is a flat list, column by column, row 0 at the bottom


def new():
    return {"board": "." * 42, "over": "", "last": [], "score": {"visitors": 0, "byte": 0, "draws": 0}, "done": []}


def drop(b, col, who):
    """Index the disc lands on, or None when the column is full."""
    for i in range(col * ROWS, col * ROWS + ROWS):
        if b[i] == ".":
            b[i] = who
            return i
    return None


def winner(b):
    for l in LINES:
        if b[l[0]] != "." and b[l[0]] == b[l[1]] == b[l[2]] == b[l[3]]:
            return b[l[0]], l
    return ("draw", []) if "." not in b else (None, [])


def worth(b):
    v = 0
    for l in LINES:
        s = [b[i] for i in l]
        y, r = s.count(BOT), s.count(ME)
        if y and not r:
            v += (0, 1, 5, 25)[y] if y < 4 else 0
        elif r and not y:
            v -= (0, 1, 5, 25)[r] if r < 4 else 0
    return v + 3 * sum((b[i] == BOT) - (b[i] == ME) for i in range(3 * ROWS, 4 * ROWS))


def search(b, depth, lo, hi, bot):
    w, _ = winner(b)
    if w:
        return {BOT: 10000 + depth, ME: -10000 - depth}.get(w, 0)
    if not depth:
        return worth(b)
    for c in (3, 2, 4, 1, 5, 0, 6):
        i = drop(b, c, BOT if bot else ME)
        if i is None:
            continue
        v = search(b, depth - 1, lo, hi, not bot)
        b[i] = "."
        if bot:
            lo = max(lo, v)
        else:
            hi = min(hi, v)
        if lo >= hi:
            break
    return lo if bot else hi


def think(b):
    """Byte looks four moves ahead, so it is good but beatable."""
    best = []
    for c in range(COLS):
        i = drop(b, c, BOT)
        if i is not None:
            best.append((search(b, 3, -99999, 99999, False), c))
            b[i] = "."
    top = max(v for v, _ in best)
    return random.choice([c for v, c in best if v == top])


def play(st, col):
    """Plays one visitor move and Byte's answer. Returns the message for the visitor."""
    if st["over"]:
        st.update(board="." * 42, over="", last=[])
    b = list(st["board"])
    i = drop(b, col, ME)
    if i is None:
        return f"Column {col + 1} is full, so nothing changed. Please pick another one."
    last, said = [i], f"You dropped a red disc in column {col + 1}."
    w, _ = winner(b)
    if not w:
        c = think(b)
        last.append(drop(b, c, BOT))
        said += f" Byte answered in column {c + 1}."
        w, _ = winner(b)
    if w:
        key = {ME: "visitors", BOT: "byte", "draw": "draws"}[w]
        st["score"][key] += 1
        said += {ME: " **Four in a row, you won! 🎉**", BOT: " **Byte made four in a row and wins this one.**", "draw": " **The board is full: it's a draw!**"}[w] + " The next move starts a new game."
    else:
        said += " It's your turn again."
    st.update(board="".join(b), over=w or "", last=last)
    return said


THEMES = {"light": dict(card="#eaf0fc", line="#c9d6ee", ink="#1c2541", sub="#4a5678", board="#5268b0", edge="#3f5293", hole="#eaf0fc"),
          "dark": dict(card="#0d1330", line="#26325c", ink="#f3f5ff", sub="#b3bddb", board="#34457c", edge="#26325c", hole="#0d1330")}
DISC = {ME: ("#e0564a", "#b83f35"), BOT: ("#ffc44d", "#d99a22")}


def disc(who, x, y, r=38):
    a, z = DISC[who]
    s = f'<circle cx="{x}" cy="{y}" r="{r}" fill="{a}"/><circle cx="{x}" cy="{y}" r="{r - 9}" fill="none" stroke="{z}" stroke-width="5"/>'
    if who == BOT:  # Byte's discs carry the smiley
        u = r // 7
        s += "".join(R(x - 2.5 * u + c * u, y - 2.5 * u + q * u, u, u, "#8a5a10") for q in range(5) for c in range(5) if FACE[q][c] == "X")
    return s


def draw(st, t):
    b, sc = st["board"], st["score"]
    _, line = winner(b)
    head = {"": "Your turn! You are red.", ME: "Visitors win this round!", BOT: "Byte wins this round!", "draw": "It's a draw!"}[st["over"]]
    s = R(0, 0, 700, 712, t["card"]) + f'<text x="350" y="46" text-anchor="middle" font-size="34" font-weight="700" fill="{t["ink"]}">{head}</text>'
    s += f'<text x="350" y="80" text-anchor="middle" font-size="22" fill="{t["sub"]}">Visitors {sc["visitors"]}  ·  Byte {sc["byte"]}  ·  Draws {sc["draws"]}</text>'
    pos = lambda i: (50 + i // ROWS * 100, 154 + (ROWS - 1 - i % ROWS) * 98)
    holes = "".join(f"M{x - 40} {y}a40 40 0 1 0 80 0a40 40 0 1 0 -80 0z" for x, y in map(pos, range(42)))
    s += R(0, 100, 700, 612, t["hole"])
    for i, who in enumerate(b):
        if who != ".":
            x, y = pos(i)
            k = st["last"].index(i) if i in st["last"] else -1
            s += f'<g{f""" class="d" style="--h:{60 - y}px;animation-delay:{.3 + k * .9:.1f}s" """ if k >= 0 else ""}>{disc(who, x, y)}</g>'
    s += f'<path fill="{t["board"]}" fill-rule="evenodd" d="M0 100h700v612h-700z{holes}"/><path d="{holes}" fill="none" stroke="{t["edge"]}" stroke-width="5"/>'
    s += "".join(f'<circle class="win" cx="{x}" cy="{y}" r="42" fill="none" stroke="#fff" stroke-width="7"/>' for x, y in (pos(i) for i in line))
    css = """@keyframes d{0%{transform:translateY(var(--h))}55%{transform:none}72%{transform:translateY(-26px)}88%,100%{transform:none}}@keyframes win{50%{opacity:.15}}
.d{animation:d .75s ease-in backwards}.win{animation:win 1.2s ease-in-out infinite}@media (prefers-reduced-motion:reduce){*{animation:none!important}}"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 712" role="img" aria-label="Connect Four. {head}"><style>{css}</style><clipPath id="r"><rect width="700" height="712" rx="18"/></clipPath>'
            f'<g clip-path="url(#r)" font-family="{SANS}">{s}</g><rect x="1" y="1" width="698" height="710" rx="17" fill="none" stroke="{t["line"]}" stroke-width="2"/></svg>')


def api(method, path, body=None):
    req = urllib.request.Request(f"{API}/repos/{REPO}/{path}", method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json", "User-Agent": "profile-game"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or "null")


def main():
    cmd, folder = sys.argv[1:3]
    path = lambda f: os.path.join(folder, f)
    if cmd == "play":
        st = json.load(open(path("state.json"), encoding="utf-8")) if os.path.exists(path("state.json")) else new()
        found = [i for i in api("GET", "issues?state=open&sort=created&direction=asc&per_page=100") if "pull_request" not in i and i["title"].startswith("c4|")]
        answers = []
        for issue in found[:20]:
            n, m = issue["number"], MOVE.fullmatch(issue["title"].strip())
            if n in st["done"]:
                text = "This move is already on the board."  # published earlier, but closing it failed
            else:
                text = play(st, int(m[1]) - 1) if m else "I can only read moves for columns 1 to 7. Please use the buttons on the profile."
                st["done"] = (st["done"] + [n])[-100:]
            answers.append([n, text])
        for name, theme in THEMES.items():
            with open(path(f"board-{name}.svg"), "w", encoding="utf-8", newline="\n") as f:
                f.write(draw(st, theme))
        json.dump(st, open(path("state.json"), "w", encoding="utf-8"))
        json.dump(answers, open(path("answers.json"), "w", encoding="utf-8"))
        print(f"{len(answers)} move(s), score {st['score']}")
    elif cmd == "reply":
        for n, text in json.load(open(path("answers.json"), encoding="utf-8")):
            img = f"https://raw.githubusercontent.com/{REPO}/{sys.argv[3]}/board-light.svg"
            back = f"https://github.com/{REPO.split('/')[0]}"
            api("POST", f"issues/{n}/comments", {"body": f'{text}\n\n<img src="{img}" alt="The board after this move" width="380">\n\n[Back to the profile to play again]({back}). The board there can take up to five minutes to catch up.'})
            api("PATCH", f"issues/{n}", {"state": "closed", "state_reason": "completed"})
            print("answered", n)


if __name__ == "__main__":
    main()
