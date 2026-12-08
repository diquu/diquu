import json
import os
import re
import sys
import urllib.error
import urllib.parse
import unicodedata
import urllib.request
from collections import Counter

username = os.environ.get("GITHUB_REPOSITORY_OWNER") or "diquu"
token = os.environ.get("GITHUB_TOKEN", "")

headers = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "contributions-list",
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

lines = []
for repo, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].lower())):
    if repo.split("/", 1)[0].lower() == username.lower():
        continue
    try:
        info = api(f"/repos/{repo}")
        url = info.get("html_url") or f"https://github.com/{repo}"
        raw = "".join(
            ch
            for ch in (info.get("description") or "")
            if unicodedata.category(ch) != "So" and ord(ch) != 0xFE0F
        )
        desc = " ".join(raw.split())
    except urllib.error.HTTPError:
        url = f"https://github.com/{repo}"
        desc = ""
    pr = "pull request" if count == 1 else "pull requests"
    line = f"- [{repo}]({url})"
    line += f": {desc} · {count} {pr}" if desc else f" · {count} {pr}"
    lines.append(line)

readme_path = os.path.join(os.path.dirname(__file__), "..", "..", "README.md")
with open(readme_path, encoding="utf-8") as f:
    readme = f.read()

pattern = re.compile(
    r"<!-- contributions:start -->.*?<!-- contributions:end -->", re.S
)
block = "<!-- contributions:start -->\n" + "\n".join(lines) + "\n<!-- contributions:end -->"
if not pattern.search(readme):
    sys.exit("contributions markers not found in README.md")

with open(readme_path, "w", encoding="utf-8") as f:
    f.write(pattern.sub(block, readme))

print(f"wrote {len(lines)} contributed repositories")
