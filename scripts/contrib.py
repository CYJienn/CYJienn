"""Reads a user's public contributions, one calendar year at a time. Standard library only.

Usage: python scripts/contrib.py <github-user>   (prints every year as JSON, for scripts/snake.mjs)
"""
import datetime as dt, json, os, re, sys, urllib.request


KL = dt.timezone(dt.timedelta(hours=8))
FIRST = 2026  # the pictures play every year from this one to the current one, then start again
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]


def today():
    return dt.datetime.now(KL).date()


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


def whole(year, found, now):
    """[(date, count, level)] from 1 January to 31 December. Days that have not come yet are empty."""
    days = [dt.date(year, 1, 1) + dt.timedelta(days=i) for i in range(366)]
    days = [d for d in days if d.year == year]
    # GitHub's day starts at 8 am in Malaysia, so today may still be missing. Anything older must be there.
    gaps = sum(1 for d in days if d < now and d not in found)
    if gaps:
        raise ValueError(f"{gaps} days of {year} are missing, refusing to draw a broken picture")
    return [(d, *(found.get(d, (0, 0)) if d <= now else (0, 0))) for d in days]


def calendar(user, year, now=None, timeout=30, get=get):
    """One whole year from the public contributions page. Needs no token."""
    now = now or today()
    try:
        found = parse(get(f"https://github.com/users/{user}/contributions?from={year}-01-01&to={year}-12-31", timeout=timeout))
    except OSError:
        if now != dt.date(year, 1, 1):  # on New Year's morning GitHub may not know the new year yet
            raise
        found = {}
    return whole(year, found, now)


def years(user):
    """{year: [(date, count, level)]} from FIRST to now. Uses the GraphQL API when GITHUB_TOKEN is set."""
    now, token = today(), os.environ.get("GITHUB_TOKEN")
    span = range(FIRST, now.year + 1)
    if not token:
        return {y: calendar(user, y, now) for y in span}
    parts = " ".join(f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")'
                     "{contributionCalendar{weeks{contributionDays{date contributionCount contributionLevel}}}}" for y in span)
    q = "query($u:String!){user(login:$u){" + parts + "}}"
    r = json.loads(get("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": user}}).encode(), {"Authorization": f"Bearer {token}"}))
    if r.get("errors"):
        raise ValueError(r["errors"])
    out = {}
    for y in span:
        weeks = r["data"]["user"][f"y{y}"]["contributionCalendar"]["weeks"]
        found = {dt.date.fromisoformat(d["date"]): (d["contributionCount"], LEVELS.index(d["contributionLevel"])) for w in weeks for d in w["contributionDays"]}
        out[y] = whole(y, found, now)
    return out


def counts(years):
    """{year: [(date, count)]} for the city and the arcade game."""
    return {y: [(d, n) for d, n, _ in data] for y, data in years.items()}


def so_far(years, now=None):
    """[(date, count)] across all years, up to today, for Byte."""
    now = now or today()
    return [(d, n) for data in years.values() for d, n, _ in data if d <= now]


def dump(years):
    return json.dumps({y: [(str(d), n, level) for d, n, level in data] for y, data in years.items()})


if __name__ == "__main__":
    print(dump(years(sys.argv[1])))
