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
    """잔디 구장 위의 막대. 바닥은 4주마다 줄무늬, 막대는 흰색에서 금색으로."""
    hw, hh, ox, oy = 12.5, 7.2, 150, 170
    cells = [(w, d, day["contributionCount"]) for w, wk in enumerate(weeks) for d, day in enumerate(wk["contributionDays"])]
    top_n = max(n for _, _, n in cells) or 1
    out = []
    for w, d, n in sorted(cells, key=lambda c: (c[0] + c[1], c[0])):
        x, y = ox + (w - d) * hw + 7 * hw, oy + (w + d) * hh
        if n == 0:
            h, base = 3, (0.385, 0.72, 0.50 if (w // 4) % 2 else 0.44)
            cols = [rgb(*base), rgb(base[0], base[1], base[2] * 0.78), rgb(base[0], base[1], base[2] * 0.62)]
        else:
            h = 6 + 16 * math.log2(1 + n)
            t = min(1.0, math.log2(1 + n) / math.log2(1 + top_n))      # 0 = 흰색, 1 = 금색
            hue, sat, val = 0.125, 0.08 + 0.72 * t, 0.98 - 0.12 * t
            cols = [rgb(hue, sat, val), rgb(hue, sat, val * 0.74), rgb(hue, sat, val * 0.55)]
        top = f"{x},{y-h} {x+hw},{y+hh-h} {x},{y+2*hh-h} {x-hw},{y+hh-h}"
        left = f"{x-hw},{y+hh-h} {x},{y+2*hh-h} {x},{y+2*hh} {x-hw},{y+hh}"
        right = f"{x+hw},{y+hh-h} {x},{y+2*hh-h} {x},{y+2*hh} {x+hw},{y+hh}"
        out.append(f'<polygon points="{left}" fill="{cols[1]}"/><polygon points="{right}" fill="{cols[2]}"/><polygon points="{top}" fill="{cols[0]}"/>')
    return "".join(out)


def donut(langs, cx, cy, r):
    total = sum(v for _, v, _ in langs) or 1
    out, a = [], -math.pi / 2
    for i, (name, size, color) in enumerate(langs):
        b = a + 2 * math.pi * size / total
        big = 1 if b - a > math.pi else 0
        p = lambda t, rr: f"{cx + rr*math.cos(t):.1f},{cy + rr*math.sin(t):.1f}"
        out.append(f'<path d="M{p(a,r)} A{r},{r} 0 {big} 1 {p(b,r)} L{p(b,r*0.56)} A{r*0.56},{r*0.56} 0 {big} 0 {p(a,r*0.56)} Z" '
                   f'fill="{color}" stroke="#0b1f14" stroke-width="1.5"/>')
        out.append(f'<rect x="{cx+r+28}" y="{cy-r*0.55+i*30}" width="18" height="18" fill="{color}"/>'
                   f'<text x="{cx+r+54}" y="{cy-r*0.55+i*30+15}" class="t">{name} {100*size/total:.0f}%</text>')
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
    total = c["contributionCalendar"]["totalContributions"]
    year = weeks[-1]["contributionDays"][-1]["date"][:4]
    F = "-apple-system,Segoe UI,Apple SD Gothic Neo,Malgun Gothic,Helvetica,Arial,sans-serif"
    board = "".join(
        f'<rect x="{x}" y="96" width="190" height="78" rx="10" fill="#06120b" stroke="#d4af37" stroke-opacity="0.45"/>'
        f'<text x="{x+95}" y="136" text-anchor="middle" font-family="{F}" font-size="34" font-weight="800" fill="#d4af37">{val:,}</text>'
        f'<text x="{x+95}" y="161" text-anchor="middle" font-family="{F}" font-size="14" fill="#cfe3d5">{label}</text>'
        for x, val, label in [(640, commits, "GOALS · commits"), (845, c["totalPullRequestContributions"], "ASSISTS · pull requests"),
                              (1050, c["totalRepositoryContributions"], "APPEARANCES · repos")])
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 850" width="1280" height="850">'
           f'<style>.t{{font:20px {F};fill:#fff}}</style>'
           f'<rect width="1280" height="850" rx="18" fill="#0b1f14"/>'
           f'<text x="48" y="62" font-family="{F}" font-size="32" font-weight="800" fill="#fff">SEASON {year}</text>'
           f'<text x="300" y="62" font-family="{F}" font-size="17" fill="#d4af37">{total:,} contributions · last 12 months</text>'
           f'{board}{bars(weeks)}'
           f'<text x="70" y="490" font-family="{F}" font-size="18" font-weight="700" fill="#d4af37">POSSESSION · languages</text>'
           f'{donut(langs, 190, 650, 115)}</svg>')
    open(path, "w").write(svg)
    print("total", c["contributionCalendar"]["totalContributions"], "commits", commits, "langs", [k for k, _, _ in langs], "weeks", len(weeks))


if __name__ == "__main__":
    main(sys.argv[1])
