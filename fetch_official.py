#!/usr/bin/env python3
"""Fetch official-source counts for Govdirectory/Japan and compare with the WikiProject page.

Auto-fetchable sources:
  - Independent Administrative Agencies (独立行政法人): Soumu PDF, count of corporate numbers.
  - Consular Offices (領事事務所): MOFA zaigai page via Wayback Machine (MOFA blocks direct fetch).

Not auto-fetchable (documented, left to page-sync):
  - Courts: databook PDF table layout is scrambled in text extraction; a silent
    mis-parse would corrupt expected values. Kept on page-derived sync.
  - Statutory counts (prefectures, designated/core cities, ministries): stable;
    page-sync covers them.

Output: comparison table official vs page. Exit 1 if any mismatch (CI-visible).
"""

import json
import re
import sys
import urllib.parse
import urllib.request

UA = "govdirectory-japan-checker/1.0 (contact: page maintainer)"
PAGE = "https://www.wikidata.org/w/index.php?title=Wikidata:WikiProject_Govdirectory/Japan&action=raw"
SOUmu_PDF = "https://www.soumu.go.jp/main_content/001000284.pdf"
MOFA_ZAIGAI = "https://www.mofa.go.jp/mofaj/link/zaigai/index.html"


def fetch(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def count_indep_agencies() -> int | None:
    try:
        data = fetch(SOUmu_PDF)
    except Exception as exc:  # noqa: BLE001
        print(f"indep-agencies: fetch failed: {exc}")
        return None
    path = "/tmp/soumu_indep_official.pdf"
    open(path, "wb").write(data)
    try:
        from pypdf import PdfReader
    except ModuleNotFoundError:
        print("indep-agencies: pypdf not installed")
        return None
    text = PdfReader(path).pages[0].extract_text() or ""
    nums = set(re.findall(r"法人番号(\d{13})", text.replace("\n", " ")))
    # The official list has 86 entries. Handle the two known split-line names.
    return len(nums)


def count_consular_offices() -> int | None:
    # MOFA blocks direct fetch (403). Use Wayback Machine's latest snapshot.
    try:
        info = json.loads(
            fetch(
                "http://archive.org/wayback/available?url="
                + urllib.parse.quote(MOFA_ZAIGAI, safe=""),
                timeout=30,
            )
        )
    except Exception as exc:  # noqa: BLE001
        print(f"consular-offices: wayback availability failed: {exc}")
        return None
    snap = info.get("archived_snapshots", {}).get("closest", {})
    url = snap.get("url")
    if not url:
        print("consular-offices: no wayback snapshot")
        return None
    for attempt in range(3):
        try:
            html = fetch(url).decode("utf-8", errors="replace")
            break
        except Exception as exc:  # noqa: BLE001
            if attempt == 2:
                print(f"consular-offices: wayback fetch failed: {exc}")
                return None
            import time

            time.sleep(15)
    names = set(re.findall(r"([^\s<>（）]+?)領事事務所", html))
    names = {n for n in names if n.startswith("在")}
    return len(names)


def parse_page_expected() -> dict[str, str]:
    page = fetch(PAGE).decode()
    return dict(re.findall(r"w\.wiki/(\w+)[^\n]*?\(should be ([0-9xX]+)\)", page))


def main() -> int:
    official = {
        "FMXJ 独立行政法人": count_indep_agencies(),
        "FK32 領事事務所": count_consular_offices(),
    }
    page = parse_page_expected()
    mismatches = []
    for label, val in official.items():
        code = label.split()[0]
        page_val = page.get(code, "?")
        status = "MATCH" if (val is not None and str(val) == page_val) else "MISMATCH"
        if status == "MISMATCH":
            mismatches.append(f"{label}: official={val} page should-be={page_val}")
        print(f"{status:8} {label}: official={val} page={page_val}")
    if mismatches:
        print("\nPage needs update:", file=sys.stderr)
        for m in mismatches:
            print(" ", m, file=sys.stderr)
        return 1
    print("\nAll official values match the page.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
