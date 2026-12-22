"""Generate assets/languages.svg with the most used languages across PeFz's repos.

Uses only the Python standard library. If GH_TOKEN is set (with `repo` scope),
private repositories are included as well.
"""
import json
import os
import urllib.request
from pathlib import Path

USER = os.environ.get("GH_USER", "PeFz")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
OUTPUT = Path(__file__).resolve().parent.parent / "assets" / "languages.svg"
TOP_N = 6

# Generated / boilerplate languages (e.g. Flutter native runners) that would distort the chart
EXCLUDED_LANGS = {
    "M4", "CMake", "C++", "C", "Objective-C", "Objective-C++", "Swift",
    "Batchfile", "Shell", "PowerShell", "Makefile", "Dockerfile", "Ruby",
}
EXCLUDED_REPOS = {"pefz", "pefz.README"}

COLORS = {
    "Dart": "#00B4AB", "Java": "#b07219", "Python": "#3572A5", "PHP": "#4F5D95",
    "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "HTML": "#e34c26",
    "CSS": "#663399", "Kotlin": "#A97BFF", "Svelte": "#ff3e00", "Go": "#00ADD8",
    "Rust": "#dea584", "C#": "#178600", "Vue": "#41b883", "SQL": "#e38c00",
    "PLpgSQL": "#336790", "Other": "#8b949e",
}


def api(url: str):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "pefz-readme"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def fetch_repos():
    if TOKEN:
        try:
            repos = api("https://api.github.com/user/repos?affiliation=owner&per_page=100")
            if repos and repos[0]["owner"]["login"].lower() == USER.lower():
                return repos
        except Exception:
            pass
    return api(f"https://api.github.com/users/{USER}/repos?per_page=100")


def collect():
    totals: dict[str, int] = {}
    for repo in fetch_repos():
        if repo["fork"] or repo["name"] in EXCLUDED_REPOS:
            continue
        for lang, size in api(repo["languages_url"]).items():
            if lang not in EXCLUDED_LANGS:
                totals[lang] = totals.get(lang, 0) + size
    return totals


def build_svg(totals: dict[str, int]) -> str:
    total = sum(totals.values()) or 1
    items = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    top = items[:TOP_N]
    rest = sum(v for _, v in items[TOP_N:])
    if rest:
        top.append(("Other", rest))
    data = [(name, size / total * 100) for name, size in top]

    width, pad, bar_w = 420, 25, 370
    rows = (len(data) + 1) // 2
    height = 110 + rows * 28

    # Stacked bar
    bar, x = [], pad
    for name, pct in data:
        w = bar_w * pct / 100
        bar.append(f'<rect x="{x:.2f}" y="62" width="{w:.2f}" height="10" '
                   f'fill="{COLORS.get(name, "#8b949e")}"/>')
        x += w

    # Legend (2 columns)
    legend = []
    for i, (name, pct) in enumerate(data):
        col, row = i % 2, i // 2
        lx, ly = pad + col * 190, 104 + row * 28
        legend.append(
            f'<g class="item" style="animation-delay:{0.15 * i + 0.3:.2f}s" transform="translate({lx},{ly})">'
            f'<circle cx="6" cy="-4" r="6" fill="{COLORS.get(name, "#8b949e")}"/>'
            f'<text x="20" y="0" class="lang">{name}</text>'
            f'<text x="165" y="0" class="pct" text-anchor="end">{pct:.1f}%</text></g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Most used languages">
  <title>Most used languages</title>
  <style>
    .title {{ font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: #58a6ff; }}
    .lang  {{ font: 400 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: #c9d1d9; }}
    .pct   {{ font: 600 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: #8b949e; }}
    .item  {{ opacity: 0; animation: fade .5s ease-in-out forwards; }}
    .bar   {{ animation: grow 1s ease-in-out forwards; transform-box: fill-box; transform-origin: left; transform: scaleX(0); }}
    @keyframes fade {{ to {{ opacity: 1; }} }}
    @keyframes grow {{ to {{ transform: scaleX(1); }} }}
  </style>
  <rect x="0.5" y="0.5" rx="8" width="{width - 1}" height="{height - 1}" fill="#0d1117" stroke="#30363d"/>
  <text x="{pad}" y="38" class="title">💻 Most Used Languages</text>
  <clipPath id="clip"><rect x="{pad}" y="62" width="{bar_w}" height="10" rx="5"/></clipPath>
  <g clip-path="url(#clip)"><g class="bar">{"".join(bar)}</g></g>
  {"".join(legend)}
</svg>
'''


def main():
    totals = collect()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_svg(totals), encoding="utf-8")
    print(f"Wrote {OUTPUT}: {totals}")


if __name__ == "__main__":
    main()
