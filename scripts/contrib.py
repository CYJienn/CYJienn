"""Reads a user's public contribution calendar. Standard library only."""
import datetime as dt, json, os, re, urllib.request


KL = dt.timezone(dt.timedelta(hours=8))


def get(url, data=None, headers=None, timeout=30):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-city", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8")


def parse(html):
    """{date: (count, level)} from GitHub's calendar page. Levels go from 0 (empty) to 4 (busiest)."""
    cells, out = {}, {}
    for td in re.findall(r"<td[^>]*data-date=[^>]*>", html):
        at = lambda k: re.search(rf'\b{k}="([^"]+)"', td)[1]
        cells[at("id")] = dt.date.fromisoformat(at("data-date")), int(at("data-level"))
    for ref, text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)<', html):
        if ref in cells:
            n = re.match(r"\s*([\d,]+) contribution", text)
            out[cells[ref][0]] = int(n[1].replace(",", "")) if n else 0, cells[ref][1]
    return out


def calendar(user, today=None, timeout=30, get=get):
    """[(date, count, level)] for the last year up to today in Malaysia, oldest first. Needs no token."""
    today, url = today or dt.datetime.now(KL).date(), f"https://github.com/users/{user}/contributions"
    out = parse(get(url, timeout=timeout))
    if len(out) < 300:
        raise ValueError(f"only {len(out)} days found, refusing to draw a broken picture")
    if today not in out:  # GitHub's day starts at 8 am in Malaysia; its view of the whole year already has the days ahead
        try:
            ahead = parse(get(f"{url}?from={today.year}-12-01&to={today.year}-12-31", timeout=timeout))
            out.update({d: v for d, v in ahead.items() if max(out) < d <= today})
        except (OSError, TypeError, ValueError) as e:
            print("could not look ahead:", repr(e))
    last = max(out)
    first = last - dt.timedelta(days=(last.weekday() + 1) % 7 + 52 * 7)  # 53 columns, like GitHub
    return [(d, *out[d]) for d in sorted(out) if d >= first]


def days(user):
    """[(date, count)] for the last year, oldest first."""
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return [(d, n) for d, n, _ in calendar(user)]
    q = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"
    r = json.loads(get("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": user}}).encode(), {"Authorization": f"Bearer {token}"}))
    weeks = r["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    out = sorted((dt.date.fromisoformat(d["date"]), d["contributionCount"]) for w in weeks for d in w["contributionDays"])
    if len(out) < 300:
        raise ValueError(f"only {len(out)} days found, refusing to draw a broken picture")
    return out
