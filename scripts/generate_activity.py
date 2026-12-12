#!/usr/bin/env python3
"""Sinh assets/activity.svg - thẻ GitHub Activity gọn, cùng bảng màu với banner/tech-stack."""
import json, math, os, sys, urllib.request
from datetime import date

LOGIN = os.environ.get("GH_LOGIN", "giangtruongtg")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT", "assets/activity.svg")
WEEKS = 30  # số tuần hiển thị trong heatmap

QUERY = """
query($login:String!){
  user(login:$login){
    followers{totalCount}
    repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){nodes{stargazerCount}}
    contributionsCollection{contributionCalendar{totalContributions
      weeks{contributionDays{date contributionCount}}}}
  }
}"""

def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]

def mock():
    import random
    random.seed(3)
    weeks = []
    for w in range(53):
        weeks.append({"contributionDays": [
            {"date": "2026-01-01", "contributionCount": random.choice([0, 0, 0, 1, 2, 4, 7])}
            for _ in range(7)]})
    return {"followers": {"totalCount": 3},
            "repositories": {"nodes": [{"stargazerCount": 6}]},
            "contributionsCollection": {"contributionCalendar": {"totalContributions": 52, "weeks": weeks}}}

def streak(days):
    counts = [d["contributionCount"] for d in days]
    best = cur = 0
    for c in counts:
        cur = cur + 1 if c else 0
        best = max(best, cur)
    # streak hiện tại: cho phép hôm nay chưa có commit
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:
        i -= 1
    now = 0
    while i >= 0 and counts[i]:
        now += 1; i -= 1
    return now, best

def build(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    total = cal["totalContributions"]
    stars = sum(n["stargazerCount"] for n in u["repositories"]["nodes"])
    followers = u["followers"]["totalCount"]
    cur, best = streak(days)

    stats = [(total, "contributions"), (cur, "ngày streak"),
             (stars, "stars"), (followers, "followers")]

    shown = weeks[-WEEKS:]
    mx = max((d["contributionCount"] for w in shown for d in w["contributionDays"]), default=0)
    cell, gap = 9, 2
    step = cell + gap
    hx, hy = 850 - 32 - WEEKS * step + gap, 17

    cells = []
    for wi, w in enumerate(shown):
        for di, d in enumerate(w["contributionDays"]):
            c = d["contributionCount"]
            lvl = 0 if c == 0 or mx == 0 else max(1, math.ceil(4 * c / mx))
            cells.append(f'<rect class="l{lvl}" x="{hx + wi*step}" y="{hy + di*step}" '
                         f'width="{cell}" height="{cell}" rx="2"/>')

    stat_svg = []
    for i, (v, label) in enumerate(stats):
        x = 32 + i * 118
        stat_svg.append(f'<text x="{x}" y="66" class="v">{v:,}</text>'
                        f'<text x="{x}" y="84" class="k">{label}</text>')

    return f'''<svg width="850" height="110" viewBox="0 0 850 110" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GitHub activity of {LOGIN}: {total} contributions in 12 months, streak {cur} days, {stars} stars, {followers} followers">
  <style>
    :root{{--surf:#161b22;--empty:#0d1117;--bd:#263041;--tx:#e6edf3;--mu:#9aa4b2;--ac:#58a6ff}}
    @media (prefers-color-scheme: light){{:root{{--surf:#f6f8fa;--empty:#ffffff;--bd:#d0d7de;--tx:#1f2328;--mu:#59636e;--ac:#0969da}}}}
    text{{font-family:'Segoe UI',Ubuntu,Arial,sans-serif}}
    .label{{font:500 11px 'JetBrains Mono',Consolas,monospace;letter-spacing:.1em;fill:var(--ac)}}
    .v{{font-size:22px;font-weight:700;fill:var(--tx)}}
    .k{{font-size:11px;fill:var(--mu)}}
    .l0{{fill:var(--empty);stroke:var(--bd);stroke-width:.5}}
    .l1,.l2,.l3,.l4{{fill:var(--ac)}}
    .l1{{opacity:.3}} .l2{{opacity:.55}} .l3{{opacity:.8}} .l4{{opacity:1}}
  </style>
  <rect x="1" y="1" width="848" height="108" rx="12" fill="var(--surf)" stroke="var(--bd)"/>
  <text x="32" y="36" class="label">GITHUB ACTIVITY</text>
  {"".join(stat_svg)}
  {"".join(cells)}
</svg>
'''

if __name__ == "__main__":
    user = mock() if "--mock" in sys.argv else fetch()
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(build(user))
    print("wrote", OUT)
