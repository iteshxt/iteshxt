"""Build the stats card for the profile README.

Pulls a few numbers from GitHub and Hugging Face and writes
stats/stats-dark.svg and stats/stats-light.svg. If a source can't be
reached, the last known value in stats/stats.json is kept, so one flaky
API never breaks the card.

Run locally with: GH_TOKEN=$(gh auth token) python3 .github/scripts/stats.py
"""

import json
import math
import os
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

USER = "iteshxt"
HF_USER = "iteshxt"
# Markup and styling files that would crowd out the languages that matter.
SKIP_LANGUAGES = {"CSS", "HTML", "SCSS", "Blade", "Shell", "Dockerfile", "Makefile"}
OUT = Path(__file__).resolve().parents[2] / "stats"


def request_json(url, payload=None, headers=None):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json", "User-Agent": "profile-stats", **(headers or {})},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def github():
    query = """
    query($login: String!) {
      user(login: $login) {
        pullRequests { totalCount }
        contributionsCollection {
          totalCommitContributions
          totalRepositoriesWithContributedCommits
          contributionCalendar { weeks { contributionDays { contributionCount } } }
        }
        repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
          totalCount
          nodes { languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
        }
      }
    }"""
    data = request_json(
        "https://api.github.com/graphql",
        {"query": query, "variables": {"login": USER}},
        {"Authorization": f"bearer {os.environ['GH_TOKEN']}"},
    )["data"]["user"]
    cc = data["contributionsCollection"]
    days = [d["contributionCount"] for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    sizes, colors = Counter(), {}
    for repo in data["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            if e["node"]["name"] in SKIP_LANGUAGES:
                continue
            sizes[e["node"]["name"]] += e["size"]
            colors[e["node"]["name"]] = e["node"]["color"] or "#8b949e"
    total = sum(sizes.values()) or 1
    return {
        "commits": cc["totalCommitContributions"],
        "repos_committed": cc["totalRepositoriesWithContributedCommits"],
        "public_repos": data["repositories"]["totalCount"],
        "pull_requests": data["pullRequests"]["totalCount"],
        "active_days": sum(1 for c in days if c),
        "calendar_days": len(days),
        "languages": [{"name": n, "pct": 100 * s / total, "color": colors[n]} for n, s in sizes.most_common(4)],
    }


def huggingface():
    return {"hf_models": len(request_json(f"https://huggingface.co/api/models?author={HF_USER}"))}


THEMES = {
    "dark": {"bg": "#0d1117", "border": "#3d444d", "text": "#e6edf3", "muted": "#9198a1",
             "track": "#21262d", "accent": "#4493f8", "icon": "#9198a1"},
    "light": {"bg": "#ffffff", "border": "#d1d9e0", "text": "#1f2328", "muted": "#59636e",
              "track": "#eff2f5", "accent": "#0969da", "icon": "#59636e"},
}

# GitHub's own octicons (16px), so the card matches the rest of the profile.
ICONS = {
    "commit": "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
    "push": "M1 2.5A2.5 2.5 0 0 1 3.5 0h8.75a.75.75 0 0 1 .75.75v3.5a.75.75 0 0 1-1.5 0V1.5h-8a1 1 0 0 0-1 1v6.708A2.493 2.493 0 0 1 3.5 9h3.25a.75.75 0 0 1 0 1.5H3.5a1 1 0 0 0 0 2h5.750a.75.75 0 0 1 0 1.5H3.5A2.5 2.5 0 0 1 1 11.5Zm13.23 7.79h-.001l-1.224-1.224v6.184a.75.75 0 0 1-1.5 0V9.066L10.28 10.29a.75.75 0 0 1-1.06-1.061l2.505-2.504a.75.75 0 0 1 1.06 0L15.29 9.23a.751.751 0 0 1-.018 1.042.751.751 0 0 1-1.042.018Z",
    "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
    "pr": "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.750 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z",
    "model": "m8.878.392 5.25 3.045c.54.314.872.89.872 1.514v6.098a1.75 1.75 0 0 1-.872 1.514l-5.25 3.045a1.75 1.75 0 0 1-1.756 0l-5.25-3.045A1.75 1.75 0 0 1 1 11.049V4.951c0-.624.332-1.201.872-1.514L7.122.392a1.75 1.75 0 0 1 1.756 0ZM7.875 1.69l-4.63 2.685L8 7.133l4.755-2.758-4.63-2.685a.248.248 0 0 0-.25 0ZM2.5 5.677v5.372c0 .09.047.171.125.216l4.625 2.683V8.432Zm6.25 8.271 4.625-2.683a.25.25 0 0 0 .125-.216V5.677L8.75 8.432Z",
}

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"


def render(s, t):
    W, H = 840, 236
    rows = [
        ("commit", "Commits (last year)", f'{s["commits"]:,}'),
        ("push", "Repos committed to (last year)", str(s["repos_committed"])),
        ("repo", "Public repos", str(s["public_repos"])),
        ("pr", "Pull requests", str(s["pull_requests"])),
        ("model", "Models on Hugging Face", str(s["hf_models"])),
    ]
    # Ring: share of days in the last year with at least one contribution.
    share = s["active_days"] / max(s["calendar_days"], 1)
    r = 52
    circ = 2 * math.pi * r
    target = circ * (1 - share)

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">',
        "<style>",
        ".row{opacity:0;animation:fade .4s ease-in-out forwards}",
        f".ring{{stroke-dasharray:{circ:.1f};stroke-dashoffset:{circ:.1f};animation:fill 1.2s ease-out .3s forwards}}",
        "@keyframes fade{to{opacity:1}}",
        f"@keyframes fill{{to{{stroke-dashoffset:{target:.1f}}}}}",
        "@media (prefers-reduced-motion:reduce){.row{animation:none;opacity:1}"
        f".ring{{animation:none;stroke-dashoffset:{target:.1f}}}}}",
        "</style>",
        f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="8" fill="{t["bg"]}" stroke="{t["border"]}"/>',
    ]
    for i, (icon, label, value) in enumerate(rows):
        y = 38 + i * 28
        out.append(f'<g class="row" style="animation-delay:{150 + i * 120}ms" transform="translate(28 {y})">')
        out.append(f'<path transform="translate(0 -12)" fill="{t["icon"]}" d="{ICONS[icon]}"/>')
        out.append(f'<text x="28" y="0" font-size="14" font-weight="600" fill="{t["text"]}">{escape(label)}:</text>')
        out.append(f'<text x="290" y="0" font-size="14" font-weight="600" fill="{t["text"]}">{escape(value)}</text>')
        out.append("</g>")

    cx, cy = 690, 92
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["track"]}" stroke-width="8"/>')
    out.append(f'<circle class="ring" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["accent"]}" stroke-width="8" '
               f'stroke-linecap="round" transform="rotate(-90 {cx} {cy})"/>')
    out.append(f'<text x="{cx}" y="{cy + 2}" text-anchor="middle" font-size="26" font-weight="600" fill="{t["text"]}">{s["active_days"]}</text>')
    out.append(f'<text x="{cx}" y="{cy + 20}" text-anchor="middle" font-size="11" fill="{t["muted"]}">active days</text>')
    out.append(f'<text x="{cx}" y="{cy + r + 26}" text-anchor="middle" font-size="12" fill="{t["muted"]}">'
               f'in the last year ({share * 100:.0f}%)</text>')

    bx, by, bw = 28, 196, W - 56
    out.append(f'<clipPath id="bar"><rect x="{bx}" y="{by}" width="{bw}" height="8" rx="4"/></clipPath>')
    out.append(f'<g clip-path="url(#bar)"><rect x="{bx}" y="{by}" width="{bw}" height="8" fill="{t["track"]}"/>')
    x = bx
    for lang in s["languages"]:
        w = bw * lang["pct"] / 100
        out.append(f'<rect x="{x:.1f}" y="{by}" width="{w:.1f}" height="8" fill="{lang["color"]}"/>')
        x += w
    out.append("</g>")
    x = bx
    for lang in s["languages"]:
        label = f'{lang["name"]} {lang["pct"]:.0f}%'
        out.append(f'<circle cx="{x + 4}" cy="{by + 22}" r="4" fill="{lang["color"]}"/>')
        out.append(f'<text x="{x + 13}" y="{by + 26}" font-size="12" fill="{t["muted"]}">{escape(label)}</text>')
        x += 13 + 7.2 * len(label) + 18
    out.append("</svg>")
    return "\n".join(out)


def main():
    OUT.mkdir(exist_ok=True)
    state_file = OUT / "stats.json"
    stats = json.loads(state_file.read_text()) if state_file.exists() else {}
    for source in (github, huggingface):
        try:
            stats.update(source())
        except Exception as e:  # keep the last known values
            print(f"{source.__name__} failed, keeping previous values: {e}")
    state_file.write_text(json.dumps(stats, indent=2) + "\n")
    for name, theme in THEMES.items():
        (OUT / f"stats-{name}.svg").write_text(render(stats, theme) + "\n")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
