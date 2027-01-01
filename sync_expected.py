#!/usr/bin/env python3
"""Sync expected_result_count values in queries/*.rq from the WikiProject page.

The page is the single source of truth for "should be N" values. This script
fetches the page, parses "(should be N)" per shortlink, resolves the shortlink
to the query class, and rewrites the "# expected_result_count:" line in each
.rq file. Values not found on the page are left unchanged.

Usage: python3 sync_expected.py [--dry-run]
Exit 0 if no changes (or synced), 2 if any expected value was missing on the page.
"""

import json
import re
import sys
import urllib.parse
import urllib.request

PAGE = "https://www.wikidata.org/w/index.php?title=Wikidata:WikiProject_Govdirectory/Japan&action=raw"
QUERIES_DIR = "queries"

# Shortlink code -> .rq filename
SHORTLINK_TO_FILE = {
    "FMXJ": "independent-admin-agencies.rq",
    "FGWn": "ministries.rq",
    "FKbM": "supreme-court.rq",
    "FKbS": "high-courts.rq",
    "FKbV": "family-courts.rq",
    "FKba": "district-courts.rq",
    "FKbe": "summary-courts.rq",
    "FPBE": "embassies.rq",
    "FMbx": "consulates-general.rq",
    "FGXF": "permanent-missions.rq",
    "FK32": "consular-offices.rq",
    "FGXU": "prefectures.rq",
    "FLdf": "designated-cities.rq",
    "FLdh": "core-cities.rq",
    "FLdN": "second-level-units.rq",  # total across city types
}


def fetch_page() -> str:
    req = urllib.request.Request(PAGE, headers={"User-Agent": "govdirectory-japan-checker/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode()


def parse_should_be(page: str) -> dict[str, str]:
    out = {}
    for code, val in re.findall(r"w\.wiki/(\w+)[^\n]*?\(should be ([0-9xX]+)\)", page):
        out[code] = val
    return out


def set_expected(path: str, value: int) -> bool:
    s = open(path).read()
    new = re.sub(
        r"# expected_result_count: \d+",
        f"# expected_result_count: {value}",
        s,
        count=1,
    )
    if new != s:
        open(path, "w").write(new)
        return True
    return False


def main() -> int:
    dry = "--dry-run" in sys.argv
    page = fetch_page()
    values = parse_should_be(page)
    changed = []
    missing = []
    for code, fname in SHORTLINK_TO_FILE.items():
        val = values.get(code)
        if val is None or val.lower() in ("x", "X"):
            missing.append(code)
            continue
        p = f"{QUERIES_DIR}/{fname}"
        if set_expected(p, int(val)):
            changed.append(f"{fname}: {code} -> {val}")
    if changed:
        print("synced:", ", ".join(changed))
        if dry:
            return 0
        return 0
    print("no changes needed")
    if missing:
        print("no should-be value on page for:", ", ".join(missing))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
