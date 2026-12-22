"""Reads a user's public contribution calendar. Standard library only."""
import datetime as dt, json, os, re, urllib.request


def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-city", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def days(user):
    """[(date, count)] for the last year, oldest first."""
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        q = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"
        r = json.loads(get("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": user}}).encode(), {"Authorization": f"Bearer {token}"}))
        weeks = r["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        out = [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]
    else:
        html = get(f"https://github.com/users/{user}/contributions")
        ids = {}
        for td in re.findall(r"<td[^>]*data-date=[^>]*>", html):
            ids[re.search(r'\bid="([^"]+)"', td)[1]] = re.search(r'data-date="([^"]+)"', td)[1]
        out = []
        for ref, text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)<', html):
            if ref in ids:
                n = re.match(r"\s*([\d,]+) contribution", text)
                out.append((ids[ref], int(n[1].replace(",", "")) if n else 0))
    out = sorted((dt.date.fromisoformat(d), n) for d, n in out)
    if len(out) < 300:
        raise SystemExit(f"only {len(out)} days found, refusing to draw a broken picture")
    return out
