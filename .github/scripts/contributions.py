import json
import os
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from xml.sax.saxutils import escape

username = os.environ.get("GITHUB_REPOSITORY_OWNER") or "diquu"
token = os.environ.get("GITHUB_TOKEN", "")

headers = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "contributions-card",
}
if token:
    headers["Authorization"] = f"Bearer {token}"


def api(path):
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(req) as res:
        return json.load(res)


query = urllib.parse.quote(f"author:{username} type:pr")
counts = Counter()
page = 1
while True:
    data = api(f"/search/issues?q={query}&per_page=100&page={page}")
    for item in data["items"]:
        repo = item["repository_url"].removeprefix("https://api.github.com/repos/")
        counts[repo] += 1
    if page * 100 >= data["total_count"]:
        break
    page += 1

lang_colors = {
    "Rust": "#dea584",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Java": "#b07219",
    "C++": "#f34b7d",
    "C": "#8b949e",
    "Python": "#3572a5",
    "Go": "#00add8",
}

rows = []
for repo, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].lower())):
    if repo.split("/", 1)[0].lower() == username.lower():
        continue
    try:
        info = api(f"/repos/{repo}")
    except urllib.error.HTTPError:
        info = {}
    raw = "".join(
        ch
        for ch in (info.get("description") or "")
        if unicodedata.category(ch) != "So" and ord(ch) != 0xFE0F
    )
    desc = " ".join(raw.split())
    if len(desc) > 50:
        desc = desc[:50].rsplit(" ", 1)[0].rstrip(" ,") + "…"
    name = repo if len(repo) <= 27 else repo[:26].rstrip() + "…"
    rows.append((name, desc, count, lang_colors.get(info.get("language"), "#8b949e")))

palettes = {
    "contributions.svg": {
        "bg": "#ffffff",
        "border": "#d1d9e0",
        "title": "#1f2328",
        "sub": "#59636e",
        "track": "#eaeef2",
        "bar": "#2da44e",
    },
    "contributions-dark.svg": {
        "bg": "#0d1117",
        "border": "#30363d",
        "title": "#e6edf3",
        "sub": "#8b949e",
        "track": "#21262d",
        "bar": "#3fb950",
    },
}

top = 66
height = top + max(len(rows), 1) * 38 + 14
top_count = max((count for _, _, count, _ in rows), default=1)
font = "Segoe UI, Ubuntu, Helvetica, Arial, sans-serif"
assets = os.path.join(os.path.dirname(__file__), "..", "..", "assets")
os.makedirs(assets, exist_ok=True)

for filename, p in palettes.items():
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{height}" '
        f'viewBox="0 0 880 {height}" font-family="{font}" role="img">',
        f'<rect x="0.5" y="0.5" width="879" height="{height - 1}" rx="12" '
        f'fill="{p["bg"]}" stroke="{p["border"]}"/>',
        f'<text x="24" y="34" font-size="20" font-weight="600" fill="{p["title"]}">contributions</text>',
        f'<text x="24" y="54" font-size="13" fill="{p["sub"]}">external repos with pull requests by {escape(username)}</text>',
    ]
    if not rows:
        parts.append(
            f'<text x="24" y="{top + 20}" font-size="14" fill="{p["sub"]}">no contributions yet</text>'
        )
    for i, (name, desc, count, color) in enumerate(rows):
        y = top + i * 38
        filled = max(12, round(140 * count / top_count))
        prs = "pull request" if count == 1 else "pull requests"
        parts += [
            f'<circle cx="32" cy="{y + 14}" r="5" fill="{color}"/>',
            f'<text x="46" y="{y + 19}" font-size="14" font-weight="600" fill="{p["title"]}">{escape(name)}</text>',
            f'<text x="310" y="{y + 19}" font-size="13" fill="{p["sub"]}">{escape(desc)}</text>',
            f'<rect x="650" y="{y + 8}" width="140" height="12" rx="6" fill="{p["track"]}"/>',
            f'<rect x="650" y="{y + 8}" width="{filled}" height="12" rx="6" fill="{p["bar"]}"/>',
            f'<text x="856" y="{y + 19}" font-size="13" fill="{p["sub"]}" '
            f'text-anchor="end" style="font-variant-numeric:tabular-nums">{count} {prs}</text>',
        ]
    parts.append("</svg>")
    with open(os.path.join(assets, filename), "w", encoding="utf-8") as f:
        f.write("\n".join(parts))

print(f"wrote {len(rows)} contributed repositories")
