import json
import os
import random
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from xml.sax.saxutils import escape

username = os.environ.get("GITHUB_REPOSITORY_OWNER") or "diquu"
discord_user = "diquuuu"
token = os.environ.get("GITHUB_TOKEN", "")

headers = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "profile-cards",
}
if token:
    headers["Authorization"] = f"Bearer {token}"


def api(path):
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(req) as res:
        return json.load(res)


def contributions_last_year():
    query = (
        f'query {{ user(login: "{username}") {{ contributionsCollection '
        "{ contributionCalendar { totalContributions } } } }"
    )
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={**headers, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as res:
            data = json.load(res)
        return data["data"]["user"]["contributionsCollection"]["contributionCalendar"][
            "totalContributions"
        ]
    except Exception:
        return None


lang_colors = {
    "Rust": "#dea584",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Java": "#e76f00",
    "C++": "#f34b7d",
    "C": "#8b949e",
    "Python": "#3572a5",
    "Go": "#00add8",
    "PowerShell": "#5391fe",
}

user_info = api(f"/users/{username}")
own = []
page = 1
while True:
    batch = api(f"/users/{username}/repos?per_page=100&page={page}")
    own += [r for r in batch if not r["fork"]]
    if len(batch) < 100:
        break
    page += 1

stars_total = sum(r["stargazers_count"] for r in own)
lang_bytes = Counter()
for repo in own:
    lang_bytes.update(api(repo["languages_url"].removeprefix("https://api.github.com")))
lang_total = sum(lang_bytes.values()) or 1
top_langs = [(name, round(b / lang_total * 100, 1)) for name, b in lang_bytes.most_common(5)]

pr_total = api(f"/search/issues?q={urllib.parse.quote(f'author:{username} type:pr')}&per_page=1")[
    "total_count"
]
contrib_total = contributions_last_year()

stars_text = f"{stars_total / 1000:.1f}k" if stars_total >= 1000 else str(stars_total)
if stars_text.endswith(".0k"):
    stars_text = stars_text[:-3] + "k"
metrics = [
    ("Public repos", f"{user_info['public_repos']:,}"),
    ("Stars", stars_text),
    ("Pull requests", f"{pr_total:,}"),
]
if contrib_total is not None:
    metrics.append(("Contributions (1y)", f"{contrib_total:,}"))

palettes = {
    "light": {
        "bg": "#ffffff",
        "border": "#d8dee4",
        "tile": "#f6f8fa",
        "tile_border": "#d8dee4",
        "title": "#1f2328",
        "sub": "#59636e",
        "empty": "#eaeef2",
        "green": "#2da44e",
        "accent": "#5865f2",
        "greens": ["#9be9a8", "#40c463", "#30a14e", "#216e39"],
    },
    "dark": {
        "bg": "#0d1117",
        "border": "#30363d",
        "tile": "#161b22",
        "tile_border": "#30363d",
        "title": "#e6edf3",
        "sub": "#8b949e",
        "empty": "#21262d",
        "green": "#3fb950",
        "accent": "#8b9cf9",
        "greens": ["#006d32", "#26a641", "#39d353", "#56d364"],
    },
}

font = "Segoe UI, Ubuntu, Helvetica, Arial, sans-serif"


def card(height, p):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{height}" '
        f'viewBox="0 0 880 {height}" font-family="{font}" role="img">',
        f'<rect x="0.5" y="0.5" width="879" height="{height - 1}" rx="12" '
        f'fill="{p["bg"]}" stroke="{p["border"]}"/>',
    ]


def banner(p):
    parts = card(180, p)
    rng = random.Random(2026)
    gx, gy, cell, step, cols, rows_n = 560, 52, 13, 18, 15, 6
    for r in range(rows_n):
        for c in range(cols):
            x = gx + c * step
            y = gy + r * step
            u = rng.random()
            if u < 0.35:
                color = p["empty"]
            elif u < 0.55:
                color = p["greens"][0]
            elif u < 0.75:
                color = p["greens"][1]
            elif u < 0.9:
                color = p["greens"][2]
            else:
                color = p["greens"][3]
            opacity = 0.25 + 0.75 * c / (cols - 1)
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" '
                f'fill="{color}" fill-opacity="{opacity:.2f}"/>'
            )
    parts.append(
        f'<path d="M 566 148 C 630 60, 720 160, 818 70" fill="none" stroke="{p["green"]}" '
        'stroke-width="3.5" stroke-linecap="round" opacity="0.95"/>'
    )
    parts.append(
        f'<circle cx="818" cy="70" r="5" fill="{p["green"]}" stroke="{p["bg"]}" stroke-width="2"/>'
    )
    parts += [
        '<rect x="25" y="26" width="158" height="24" rx="12" fill="{0}" stroke="{1}"/>'.format(
            p["tile"], p["tile_border"]
        ),
        f'<circle cx="42" cy="38" r="4" fill="{p["green"]}"/>',
        f'<text x="52" y="42" font-size="11.5" fill="{p["title"]}">building silence ac</text>',
        f'<text x="25" y="108" font-size="54" font-weight="700" letter-spacing="-1" '
        f'fill="{p["title"]}">diquu</text>',
        f'<text x="27" y="136" font-size="15" fill="{p["sub"]}">i code when i\'m bored</text>',
        f'<text x="27" y="162" font-size="12.5" fill="{p["sub"]}">'
        "rust · java · typescript · javascript · c++ · react</text>",
    ]
    parts.append("</svg>")
    return "\n".join(parts)


stack_tiles = [
    ("Rust", "Rs", "#dea584", "#1f2328"),
    ("Java", "J", "#f33715", "#ffffff"),
    ("TypeScript", "TS", "#3178c6", "#ffffff"),
    ("JavaScript", "JS", "#f1e05a", "#1f2328"),
    ("C++", "C++", "#00599c", "#ffffff"),
    ("React", "Re", "#61dafb", "#0d1117"),
]


def stack(p):
    parts = card(104, p)
    for i, (name, glyph, color, glyph_color) in enumerate(stack_tiles):
        x = 25 + i * 140
        parts.append(
            f'<rect x="{x}" y="20" width="130" height="64" rx="12" fill="{p["tile"]}" '
            f'stroke="{p["tile_border"]}"/>'
        )
        parts.append(f'<circle cx="{x + 65}" cy="40" r="14" fill="{color}"/>')
        parts.append(
            f'<text x="{x + 65}" y="44" font-size="10" font-weight="700" fill="{glyph_color}" '
            f'text-anchor="middle">{glyph}</text>'
        )
        parts.append(
            f'<text x="{x + 65}" y="72" font-size="12.5" font-weight="600" fill="{p["title"]}" '
            f'text-anchor="middle">{name}</text>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def stats(p):
    parts = card(260, p)
    for i, level in enumerate([0, 2, 3, 1, 3, 0, 2, 1, 2]):
        ix = 25 + (i % 3) * 9
        iy = 22 + (i // 3) * 9
        color = p["empty"] if level == 0 else p["greens"][level - 1]
        parts.append(f'<rect x="{ix}" y="{iy}" width="7" height="7" rx="1.5" fill="{color}"/>')
    parts += [
        f'<text x="62" y="40" font-size="19" font-weight="600" fill="{p["title"]}">stats</text>',
        f'<text x="62" y="60" font-size="12.5" fill="{p["sub"]}">@{escape(username)} · updated weekly</text>',
        f'<line x1="440" y1="78" x2="440" y2="226" stroke="{p["border"]}"/>',
    ]
    for i, (label, value) in enumerate(metrics):
        x = 25 + (i % 2) * 204
        y = 78 + (i // 2) * 80
        parts.append(
            f'<rect x="{x}" y="{y}" width="192" height="68" rx="10" fill="{p["tile"]}" '
            f'stroke="{p["tile_border"]}"/>'
        )
        parts.append(
            f'<text x="{x + 14}" y="{y + 24}" font-size="10.5" font-weight="600" '
            f'letter-spacing="0.6" fill="{p["sub"]}">{escape(label)}</text>'
        )
        parts.append(
            f'<text x="{x + 14}" y="{y + 52}" font-size="22" font-weight="700" fill="{p["title"]}" '
            f'style="font-variant-numeric:tabular-nums">{escape(value)}</text>'
        )
    parts.append(
        f'<text x="465" y="92" font-size="13" font-weight="600" fill="{p["title"]}">top languages</text>'
    )
    for i, (name, pct) in enumerate(top_langs):
        y = 122 + i * 28
        filled = max(8, round(185 * pct / 100))
        parts.append(
            f'<text x="465" y="{y}" font-size="12.5" fill="{p["title"]}">{escape(name)}</text>'
        )
        parts.append(
            f'<rect x="575" y="{y - 10}" width="185" height="10" rx="5" fill="{p["empty"]}"/>'
        )
        parts.append(
            f'<rect x="575" y="{y - 10}" width="{filled}" height="10" rx="5" '
            f'fill="{lang_colors.get(name, "#8b949e")}"/>'
        )
        parts.append(
            f'<text x="855" y="{y}" font-size="12" fill="{p["sub"]}" text-anchor="end" '
            f'style="font-variant-numeric:tabular-nums">{pct:.1f}%</text>'
        )
    parts.append(
        f'<text x="25" y="248" font-size="11" fill="{p["sub"]}">'
        "pull requests and languages from the github api</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts)


def discord(p):
    parts = card(76, p)
    parts += [
        '<circle cx="58" cy="38" r="24" fill="#5865f2"/>',
        '<polygon points="46,34 39,25 52,29" fill="#ffffff"/>',
        '<polygon points="70,34 77,25 64,29" fill="#ffffff"/>',
        '<rect x="44" y="30" width="28" height="20" rx="9" fill="#ffffff"/>',
        '<circle cx="52" cy="40" r="2.4" fill="#5865f2"/>',
        '<circle cx="64" cy="40" r="2.4" fill="#5865f2"/>',
        f'<text x="98" y="37" font-size="16" font-weight="700" fill="{p["title"]}">'
        f"{escape(discord_user)}</text>",
        f'<text x="98" y="57" font-size="12" fill="{p["sub"]}">discord</text>',
        f'<text x="824" y="44" font-size="13" font-weight="600" fill="{p["accent"]}" '
        'text-anchor="end">say hi</text>',
        f'<line x1="834" y1="38" x2="850" y2="38" stroke="{p["accent"]}" stroke-width="2" '
        'stroke-linecap="round"/>',
        f'<polyline points="843,31 851,38 843,45" fill="none" stroke="{p["accent"]}" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
    ]
    parts.append("</svg>")
    return "\n".join(parts)


assets = os.path.join(os.path.dirname(__file__), "..", "..", "assets")
os.makedirs(assets, exist_ok=True)
for theme, p in palettes.items():
    suffix = "" if theme == "light" else "-dark"
    for name, svg in (
        ("banner", banner(p)),
        ("stack", stack(p)),
        ("stats", stats(p)),
        ("discord", discord(p)),
    ):
        with open(os.path.join(assets, f"{name}{suffix}.svg"), "w", encoding="utf-8") as f:
            f.write(svg)

print(
    f"wrote banner, stack, stats, discord cards ({len(own)} own repos, {pr_total} pull requests)"
)
