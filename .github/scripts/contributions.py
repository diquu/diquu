import json
import os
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
avatar_colors = [
    "#0969da",
    "#8250df",
    "#1a7f37",
    "#9a6700",
    "#bc4c00",
    "#d1242f",
    "#57606a",
    "#0550ae",
]

rows = []
for repo, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].lower())):
    owner = repo.split("/", 1)[0]
    if owner.lower() == username.lower():
        continue
    try:
        info = api(f"/repos/{repo}")
    except urllib.error.HTTPError:
        info = {}
    stars = info.get("stargazers_count") or 0
    stars_text = f"{stars / 1000:.1f}k" if stars >= 1000 else str(stars)
    if stars_text.endswith(".0k"):
        stars_text = stars_text[:-3] + "k"
    name = repo if len(repo) <= 21 else repo[:20].rstrip() + "…"
    owner_parts = owner.split("-")
    initials = (
        owner_parts[0][:1] + (owner_parts[1][:1] if len(owner_parts) > 1 else owner[:2][1:])
    ).upper()
    rows.append(
        (
            name,
            count,
            info.get("language") or "",
            lang_colors.get(info.get("language"), "#8b949e"),
            stars_text,
            avatar_colors[sum(owner.encode()) % len(avatar_colors)],
            initials,
        )
    )

palettes = {
    "contributions.svg": {
        "bg": "#ffffff",
        "border": "#d8dee4",
        "tile": "#f6f8fa",
        "tile_border": "#d8dee4",
        "title": "#1f2328",
        "sub": "#59636e",
        "empty": "#eaeef2",
        "greens": ["#9be9a8", "#40c463", "#30a14e", "#216e39"],
    },
    "contributions-dark.svg": {
        "bg": "#0d1117",
        "border": "#30363d",
        "tile": "#161b22",
        "tile_border": "#30363d",
        "title": "#e6edf3",
        "sub": "#8b949e",
        "empty": "#21262d",
        "greens": ["#006d32", "#26a641", "#39d353", "#56d364"],
    },
}

pad = 25
cols = 3
tile_w = 270
tile_h = 58
gap = 10
top = 78
grid_rows = (len(rows) + cols - 1) // cols
body = grid_rows * tile_h + (grid_rows - 1) * gap if grid_rows else 0
height = top + body + 46
top_count = max((count for _, count, *_ in rows), default=1)
total_prs = sum(count for _, count, *_ in rows)
font = "Segoe UI, Ubuntu, Helvetica, Arial, sans-serif"
star = (
    "6,0.5 7.8,4.2 11.8,4.6 8.8,7.4 9.7,11.3 6,9.2 "
    "2.3,11.3 3.2,7.4 0.2,4.6 4.2,4.2"
)
assets = os.path.join(os.path.dirname(__file__), "..", "..", "assets")
os.makedirs(assets, exist_ok=True)

for filename, p in palettes.items():
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{height}" '
        f'viewBox="0 0 880 {height}" font-family="{font}" role="img">',
        f'<rect x="0.5" y="0.5" width="879" height="{height - 1}" rx="12" '
        f'fill="{p["bg"]}" stroke="{p["border"]}"/>',
    ]
    for i, level in enumerate([0, 2, 3, 1, 3, 0, 2, 1, 2]):
        ix = pad + (i % 3) * 9
        iy = 22 + (i // 3) * 9
        color = p["empty"] if level == 0 else p["greens"][level - 1]
        parts.append(f'<rect x="{ix}" y="{iy}" width="7" height="7" rx="1.5" fill="{color}"/>')
    parts += [
        f'<text x="62" y="40" font-size="19" font-weight="600" fill="{p["title"]}">contributions</text>',
        f'<text x="62" y="60" font-size="12.5" fill="{p["sub"]}">'
        f'{len(rows)} repos · {total_prs} pull requests</text>',
    ]
    if not rows:
        parts.append(
            f'<text x="{pad}" y="{top + 20}" font-size="14" fill="{p["sub"]}">no contributions yet</text>'
        )
    for i, (name, count, lang, lang_color, stars_text, avatar_color, initials) in enumerate(rows):
        x = pad + (i % cols) * (tile_w + gap)
        y = top + (i // cols) * (tile_h + gap)
        ratio = count / top_count
        level = 1 if ratio < 0.35 else 2 if ratio < 0.75 else 3
        parts.append(
            f'<rect x="{x}" y="{y}" width="{tile_w}" height="{tile_h}" rx="10" '
            f'fill="{p["tile"]}" stroke="{p["tile_border"]}"/>'
        )
        parts.append(f'<circle cx="{x + 23}" cy="{y + 19}" r="11" fill="{avatar_color}"/>')
        parts.append(
            f'<text x="{x + 23}" y="{y + 23}" font-size="10" font-weight="700" fill="#ffffff" '
            f'text-anchor="middle">{escape(initials)}</text>'
        )
        parts.append(
            f'<text x="{x + 42}" y="{y + 23}" font-size="13" font-weight="600" '
            f'fill="{p["title"]}">{escape(name)}</text>'
        )
        star_x = x + tile_w - 12 - len(stars_text) * 6 - 14
        parts.append(
            f'<polygon points="{star}" transform="translate({star_x},{y + 12}) scale(0.9)" fill="{p["sub"]}"/>'
        )
        parts.append(
            f'<text x="{x + tile_w - 12}" y="{y + 23}" font-size="11" fill="{p["sub"]}" '
            f'text-anchor="end" style="font-variant-numeric:tabular-nums">{stars_text}</text>'
        )
        squares = min(count, 10)
        for s in range(squares):
            parts.append(
                f'<rect x="{x + 12 + s * 13}" y="{y + 38}" width="10" height="10" rx="2" '
                f'fill="{p["greens"][level]}"/>'
            )
        prs = "pull request" if count == 1 else "pull requests"
        parts.append(
            f'<text x="{x + 24 + squares * 13}" y="{y + 48}" font-size="11.5" fill="{p["sub"]}" '
            f'style="font-variant-numeric:tabular-nums">{count} {prs}</text>'
        )
        if lang:
            lang_x = x + tile_w - 12
            parts.append(
                f'<circle cx="{lang_x - len(lang) * 6 - 8}" cy="{y + 44}" r="3.5" fill="{lang_color}"/>'
            )
            parts.append(
                f'<text x="{lang_x}" y="{y + 48}" font-size="11" fill="{p["sub"]}" '
                f'text-anchor="end">{escape(lang)}</text>'
            )
    parts.append(
        f'<text x="{pad}" y="{height - 18}" font-size="11" fill="{p["sub"]}">'
        f'pull requests by {escape(username)}</text>'
    )
    legend_x = 880 - pad - 62 - 4 * 13 - 36
    parts.append(
        f'<text x="{legend_x}" y="{height - 18}" font-size="11" fill="{p["sub"]}">Less</text>'
    )
    for s, color in enumerate([p["empty"], *p["greens"][1:]]):
        parts.append(
            f'<rect x="{legend_x + 36 + s * 13}" y="{height - 28}" width="10" height="10" '
            f'rx="2" fill="{color}"/>'
        )
    parts.append(
        f'<text x="{legend_x + 36 + 4 * 13 + 6}" y="{height - 18}" font-size="11" '
        f'fill="{p["sub"]}">More</text>'
    )
    parts.append("</svg>")
    with open(os.path.join(assets, filename), "w", encoding="utf-8") as f:
        f.write("\n".join(parts))

print(f"wrote {len(rows)} contributed repositories")
