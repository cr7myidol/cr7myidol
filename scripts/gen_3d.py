"""GitHub 기여 기록을 입체 막대 그림(SVG)으로 그린다. 토큰은 `gh auth token` 에서 받아 환경변수 GH_TOKEN 으로 넘긴다."""
import colorsys, json, math, os, sys, urllib.request

Q = """{ viewer { login
  contributionsCollection { totalCommitContributions restrictedContributionsCount totalIssueContributions
    totalPullRequestContributions totalPullRequestReviewContributions totalRepositoryContributions
    contributionCalendar { totalContributions weeks { contributionDays { contributionCount date } } } }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false) { nodes { name stargazerCount forkCount
    languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } } } } }"""


def fetch():
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": Q}).encode(),
                                 {"Authorization": "bearer " + os.environ["GH_TOKEN"], "User-Agent": "gen-3d"})
    return json.load(urllib.request.urlopen(req))["data"]["viewer"]


def rgb(h, s, v):
    return "#%02x%02x%02x" % tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h % 1, s, v))


def bars(weeks):
    hw, hh, ox, oy = 12.5, 7.2, 150, 150
    cells = [(w, d, day["contributionCount"]) for w, wk in enumerate(weeks) for d, day in enumerate(wk["contributionDays"])]
    out = []
    for w, d, n in sorted(cells, key=lambda c: (c[0] + c[1], c[0])):
        x, y = ox + (w - d) * hw + 7 * hw, oy + (w + d) * hh
        h = 3 if n == 0 else 6 + 16 * math.log2(1 + n)
        hue, s = 0.97 + 0.95 * w / max(1, len(weeks) - 1), 0.62
        v = 0.28 if n == 0 else min(0.95, 0.55 + 0.1 * math.log2(1 + n))
        top = f"{x},{y-h} {x+hw},{y+hh-h} {x},{y+2*hh-h} {x-hw},{y+hh-h}"
        left = f"{x-hw},{y+hh-h} {x},{y+2*hh-h} {x},{y+2*hh} {x-hw},{y+hh}"
        right = f"{x+hw},{y+hh-h} {x},{y+2*hh-h} {x},{y+2*hh} {x+hw},{y+hh}"
        out.append(f'<polygon points="{left}" fill="{rgb(hue, s, v*0.72)}"/><polygon points="{right}" fill="{rgb(hue, s, v*0.52)}"/>'
                   f'<polygon points="{top}" fill="{rgb(hue, s, v)}"/>')
    return "".join(out)


def donut(langs, cx, cy, r):
    total = sum(v for _, v, _ in langs) or 1
    out, a = [], -math.pi / 2
    for i, (name, size, color) in enumerate(langs):
        b = a + 2 * math.pi * size / total
        big = 1 if b - a > math.pi else 0
        p = lambda t, rr: f"{cx + rr*math.cos(t):.1f},{cy + rr*math.sin(t):.1f}"
        out.append(f'<path d="M{p(a,r)} A{r},{r} 0 {big} 1 {p(b,r)} L{p(b,r*0.56)} A{r*0.56},{r*0.56} 0 {big} 0 {p(a,r*0.56)} Z" '
                   f'fill="{color}" stroke="#00000f" stroke-width="1.5"/>')
        out.append(f'<rect x="{cx+r+28}" y="{cy-r*0.55+i*30}" width="18" height="18" fill="{color}"/>'
                   f'<text x="{cx+r+54}" y="{cy-r*0.55+i*30+15}" class="t">{name}</text>')
        a = b
    return "".join(out)


def radar(vals, cx, cy, r):
    n, out = len(vals), []
    pt = lambda i, k: (cx + r * k * math.sin(2 * math.pi * i / n), cy - r * k * math.cos(2 * math.pi * i / n))
    for lv in range(1, 5):
        out.append('<polygon points="%s" fill="none" stroke="#aaa" stroke-width="0.8" stroke-dasharray="4 4"/>'
                   % " ".join("%.1f,%.1f" % pt(i, lv / 4) for i in range(n)))
    for i, (name, v) in enumerate(vals):
        x, y = pt(i, 1.0)
        out.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="#aaa" stroke-width="0.8" stroke-dasharray="4 4"/>')
        lx, ly = pt(i, 1.22)
        out.append(f'<text x="{lx:.1f}" y="{ly+6:.1f}" class="t" text-anchor="middle">{name}</text>')
    ks = [min(1.0, math.log10(1 + v) / 4) for _, v in vals]      # 바깥 눈금 = 10,000
    out.append('<polygon points="%s" fill="#f5b82e" fill-opacity="0.5" stroke="#f5b82e" stroke-width="3"/>'
               % " ".join("%.1f,%.1f" % pt(i, k) for i, k in enumerate(ks)))
    return "".join(out)


def main(path):
    v = fetch()
    c = v["contributionsCollection"]
    weeks = c["contributionCalendar"]["weeks"]
    size, color = {}, {}
    vendored = set(os.environ.get("SKIP_REPOS", "").split(","))   # 남의 코드가 통째로 든 저장소는 언어 집계에서 뺀다
    for repo in v["repositories"]["nodes"]:
        if repo["name"] in vendored:
            continue
        for e in repo["languages"]["edges"]:
            size[e["node"]["name"]] = size.get(e["node"]["name"], 0) + e["size"]
            color[e["node"]["name"]] = e["node"]["color"] or "#888"
    top = sorted(size.items(), key=lambda kv: -kv[1])
    langs = [(k, s, color[k]) for k, s in top[:5]]
    if top[5:]:
        langs.append(("other", sum(s for _, s in top[5:]), "#444444"))
    commits = c["totalCommitContributions"] + c["restrictedContributionsCount"]
    vals = [("Commit", commits), ("Issue", c["totalIssueContributions"]), ("PullReq", c["totalPullRequestContributions"]),
            ("Review", c["totalPullRequestReviewContributions"]), ("Repo", c["totalRepositoryContributions"])]
    stars = sum(r["stargazerCount"] for r in v["repositories"]["nodes"])
    forks = sum(r["forkCount"] for r in v["repositories"]["nodes"])
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 850" width="1280" height="850">'
           f'<style>.t{{font:22px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#fff}}.n{{font:bold 32px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#f5b82e}}</style>'
           f'<rect width="1280" height="850" fill="#00000f"/>{bars(weeks)}{radar(vals, 1010, 190, 130) if os.environ.get("RADAR") else ""}{donut(langs, 190, 640, 120)}'
           f'<text x="470" y="800" class="n">{c["contributionCalendar"]["totalContributions"]}</text>'
           f'<text x="470" y="800" class="t" dx="{18*len(str(c["contributionCalendar"]["totalContributions"]))+14}">contributions</text>'
           f'<text x="800" y="800" class="t">★ {stars}</text><text x="900" y="800" class="t">⑂ {forks}</text></svg>')
    open(path, "w").write(svg)
    print("total", c["contributionCalendar"]["totalContributions"], "commits", commits, "langs", [k for k, _, _ in langs], "weeks", len(weeks))


if __name__ == "__main__":
    main(sys.argv[1])
