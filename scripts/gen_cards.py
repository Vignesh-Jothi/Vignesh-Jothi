"""Generate anime-themed GitHub stat cards (stats, languages, heatmap) as SVGs in assets/.

Run: GITHUB_TOKEN=... python3 scripts/gen_cards.py [username]
"""
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

USER = sys.argv[1] if len(sys.argv) > 1 else "Vignesh-Jothi"
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")

QUERY = """query($login:String!){ user(login:$login){
  followers{totalCount}
  repositories(first:100, ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC){ totalCount nodes{
    stargazerCount languages(first:10){edges{size node{name color}}} } }
  contributionsCollection{ totalCommitContributions totalPullRequestContributions
    restrictedContributionsCount
    contributionCalendar{ totalContributions weeks{ contributionDays{ contributionCount } } } }
}}"""

# palette shared with assets/anime-banner.svg
# blue-hour palette
SKY = '<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0f1e3d"/><stop offset="1" stop-color="#16294f"/></linearGradient>'
AMBER, TEXT, MUTED, VERMILION = "#ffcf6b", "#e8f1ff", "#8fa6c9", "#e0452f"
LANG_COLORS = ["#ffcf6b", "#f6b27a", "#e0452f", "#5b8fd1", "#9fb8d9", "#ffd7e0", "#2f5a96", "#c9d8f0"]
FONT = "'Avenir Next','Futura','Trebuchet MS',sans-serif"


def fetch(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors") or not body.get("data", {}).get("user"):
        raise SystemExit(f"GitHub API error: {body.get('errors')}")
    return body["data"]["user"]


def card(w, h, title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">
<defs>{SKY}</defs>
<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" fill="url(#bg)" stroke="#2a4475"/>
<rect x="24" y="22" width="6" height="20" rx="1" fill="{VERMILION}"/>
<text x="40" y="38" fill="{AMBER}" font-family="{FONT}" font-size="18" font-weight="700">{escape(title)}</text>
{body}
</svg>'''


def stats_svg(u):
    repos = u["repositories"]["nodes"]
    cc = u["contributionsCollection"]
    rows = [
        ("Contributions (last year)", cc["contributionCalendar"]["totalContributions"]),
        ("Commits", cc["totalCommitContributions"]),
        ("Pull requests", cc["totalPullRequestContributions"]),
        ("Public repos", u["repositories"]["totalCount"]),
        ("Stars earned", sum(r["stargazerCount"] for r in repos)),
        ("Followers", u["followers"]["totalCount"]),
    ]
    body = "".join(
        f'<text x="24" y="{76 + i*28}" fill="{TEXT}" font-family="{FONT}" font-size="15">{label}</text>'
        f'<text x="396" y="{76 + i*28}" fill="{AMBER}" font-family="{FONT}" font-size="15" font-weight="700" text-anchor="end">{val:,}</text>'
        for i, (label, val) in enumerate(rows)
    )
    return card(420, 76 + len(rows) * 28, "Stats", body)


def langs_svg(u, top=8):
    totals = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            n = e["node"]
            totals[n["name"]] = totals.get(n["name"], 0) + e["size"]
    ranked = [(n, (sz, LANG_COLORS[i])) for i, (n, sz) in enumerate(sorted(totals.items(), key=lambda kv: -kv[1])[:top])]
    total = sum(v[0] for _, v in ranked) or 1
    bar, x = [], 24
    for name, (size, color) in ranked:
        w = 372 * size / total
        bar.append(f'<rect x="{x:.1f}" y="56" width="{w:.1f}" height="10" fill="{color}"/>')
        x += w
    legend = "".join(
        f'<circle cx="{30 + (i % 2) * 190}" cy="{101 + (i // 2) * 36}" r="5" fill="{color}"/>'
        f'<text x="{42 + (i % 2) * 190}" y="{106 + (i // 2) * 36}" fill="{TEXT}" font-family="{FONT}" font-size="14">{escape(name)} '
        f'<tspan fill="{MUTED}">{100 * size / total:.1f}%</tspan></text>'
        for i, (name, (size, color)) in enumerate(ranked)
    )
    clip = '<clipPath id="r"><rect x="24" y="56" width="372" height="10" rx="5"/></clipPath>'
    body = f'{clip}<g clip-path="url(#r)">{"".join(bar)}</g>{legend}'
    return card(420, 244, "Languages", body)  # same height as the stats card so they sit level


def heatmap_svg(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    shades = ["#1a2d55", "#2f5a96", "#5b8fd1", "#f6b27a", "#ffcf6b"]  # dark sky to lit window
    peak = max((d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]), default=0) or 1
    cells = []
    for wi, week in enumerate(cal["weeks"]):
        for di, d in enumerate(week["contributionDays"]):
            c = d["contributionCount"]
            lvl = 0 if c == 0 else min(4, 1 + int(3 * c / peak))
            cells.append(f'<rect x="{24 + wi * 15}" y="{56 + di * 15}" width="12" height="12" rx="3" fill="{shades[lvl]}"/>')
    w = 24 * 2 + len(cal["weeks"]) * 15 - 3
    note = f'<text x="{w - 24}" y="38" fill="{MUTED}" font-family="{FONT}" font-size="13" text-anchor="end">{cal["totalContributions"]:,} contributions in the last year</text>'
    return card(w, 56 + 7 * 15 + 18, "Contributions", note + "".join(cells))


# portfolio content: edit these lists to change the journey and project cards
JOURNEY = [
    ("Ambedkar Govt. Arts College", "B.Sc. Computer Science", "2020 – 2023",
     "Where I learned to build for the web."),
    ("True Tracking", "Associate Developer", "Oct 2023 – Sep 2024",
     "30% faster APIs, hardened auth and encryption, ~50% more capacity."),
    ("PickYourTrail", "SDE II", "Sep 2024 – Dec 2026",
     "LLM voice and chat agents on MCP, CRM 6x faster, 400+ daily users."),
    ("Agrya Finlabs", "AI Developer", "Dec 2026 – now",
     "Building AI products in fintech."),
]

PROJECTS = [
    ("ask-your-books", "Ask Your Books",
     "Ask plain-English questions about accounting data and get guarded, read-only answers. 100% on its own eval.",
     ["Python", "LLM", "SQLite"]),
    ("task-manager-dasktop", "Tasktronaut",
     "Local-first desktop task manager with GitHub backup, Jira sync and email reports.",
     ["TypeScript", "Desktop"]),
    ("TaskFlow", "TaskFlow",
     "A Jira-like task board with filters, priorities and status tracking.",
     ["Next.js", "Jotai", "Zod"]),
    ("dev-work-space", "DevLab",
     "My daily workspace for DSA practice, system-design notes and AI-agent context files.",
     ["React", "Vite", "Tailwind"]),
    ("laravel-blog-using-jetstream", "Laravel Blog",
     "Blog CMS with real-time features and an admin panel.",
     ["Laravel", "Filament", "Livewire"]),
    ("concepts-of-oops", "Concepts of OOP",
     "Object-oriented programming and design patterns in PHP, from beginner to advanced.",
     ["PHP", "Design patterns"]),
]


def lines(text, x, y, width, size=14, fill=TEXT, gap=20):
    import textwrap
    return "".join(
        f'<text x="{x}" y="{y + i * gap}" fill="{fill}" font-family="{FONT}" font-size="{size}">{escape(l)}</text>'
        for i, l in enumerate(textwrap.wrap(text, width))
    )


def journey_svg():
    w = 1000
    step = (w - 300) // (len(JOURNEY) - 1)  # leave ~240px for the last stop's text
    stops = []
    for i, (place, role, when, note) in enumerate(JOURNEY):
        x = 60 + i * step
        now = i == len(JOURNEY) - 1
        dot = (f'<circle cx="{x}" cy="78" r="11" fill="{AMBER}"/><circle cx="{x}" cy="78" r="5" fill="#0f1e3d"/>'
               if now else f'<circle cx="{x}" cy="78" r="8" fill="#0f1e3d" stroke="{TEXT}" stroke-width="3"/>')
        stops.append(
            dot
            + f'<text x="{x - 14}" y="122" fill="{AMBER if now else TEXT}" font-family="{FONT}" font-size="15" font-weight="700">{escape(place if len(place) < 30 else place[:28] + "…")}</text>'
            + f'<text x="{x - 14}" y="144" fill="{TEXT}" font-family="{FONT}" font-size="14">{escape(role)}</text>'
            + f'<text x="{x - 14}" y="164" fill="{MUTED}" font-family="{FONT}" font-size="13">{escape(when)}</text>'
            + lines(note, x - 14, 190, 30, size=13, fill=MUTED, gap=18)
        )
    track = (f'<line x1="40" y1="78" x2="{w - 40}" y2="78" stroke="#2f5a96" stroke-width="6" stroke-linecap="round"/>'
             f'<line x1="{60 + (len(JOURNEY) - 1) * step}" y1="78" x2="{w - 40}" y2="78" stroke="{AMBER}" stroke-width="6" stroke-dasharray="2 10" stroke-linecap="round"/>')
    return card(w, 250, "Journey", track + "".join(stops))


def project_svg(title, desc, tags):
    chips, x = [], 24
    for t in tags:
        cw = 20 + 6.6 * len(t)
        chips.append(f'<rect x="{x}" y="128" width="{cw:.0f}" height="24" rx="12" fill="#1d3766"/>'
                     f'<text x="{x + cw / 2:.0f}" y="145" fill="{TEXT}" font-family="{FONT}" font-size="12" text-anchor="middle">{escape(t)}</text>')
        x += cw + 8
    return card(410, 172, title, lines(desc, 24, 72, 50, size=14, fill=MUTED) + "".join(chips))


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN")
    u = fetch(token)
    cards = [("stats", stats_svg(u)), ("languages", langs_svg(u)), ("heatmap", heatmap_svg(u)), ("journey", journey_svg())]
    cards += [(f"project-{repo}", project_svg(t, d, tags)) for repo, t, d, tags in PROJECTS]
    for name, svg in cards:
        assert svg.startswith("<svg") and svg.rstrip().endswith("</svg>")
        with open(os.path.join(OUT, f"{name}.svg"), "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"wrote assets/{name}.svg")


if __name__ == "__main__":
    main()
