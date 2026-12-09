import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")

PRIVATE_OK = {"https://github.com/diquu/SSA-Downloader"}

urls = sorted(set(re.findall(r"https?://[^\s\"'<>),]+", README)))
local_refs = sorted(set(re.findall(r"assets/[A-Za-z0-9._/-]+", README)))

failures = []

for ref in local_refs:
    if not (ROOT / ref).is_file():
        failures.append(f"missing local asset: {ref}")

for url in urls:
    if url in PRIVATE_OK:
        print(f"skipped (private repo): {url}")
        continue
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "check-profile"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            status = resp.status
    except urllib.error.HTTPError as e:
        if e.code in (405, 403):
            try:
                req2 = urllib.request.Request(url, headers={"User-Agent": "check-profile", "Range": "bytes=0-1023"})
                with urllib.request.urlopen(req2, timeout=15) as resp:
                    status = resp.status
            except Exception as e2:
                failures.append(f"{url} -> {e2}")
                continue
        else:
            failures.append(f"{url} -> HTTP {e.code}")
            continue
    except Exception as e:
        failures.append(f"{url} -> {e}")
        continue
    if status >= 400:
        failures.append(f"{url} -> HTTP {status}")

print(f"checked {len(urls)} urls and {len(local_refs)} local assets")
if failures:
    print("FAILURES:")
    for f in failures:
        print(f"  {f}")
    sys.exit(1)
print("all links and local assets resolve")
