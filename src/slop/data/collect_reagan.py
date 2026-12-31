"""Collect Ronald Reagan's Saturday radio addresses (1982-1989) from the
UCSB American Presidency Project (presidency.ucsb.edu).

Presidential speeches are US government works: public domain.
The site's robots.txt asks for a 10-second crawl delay; the Fetcher honours it,
so a full run takes about an hour. Resume-safe: already saved items are skipped.

Run: ~/miniforge3/envs/anti-ai-slop/bin/python src/slop/data/collect_reagan.py
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, Fetcher, check_budget, load_manifest, save_manifest, write_atomic  # noqa: E402

VOICE = "reagan"
BASE = "https://www.presidency.ucsb.edu"
CATEGORY = BASE + "/documents/app-categories/spoken-addresses-and-remarks/presidential/saturday-weekly-addresses"
LICENSE = "Public domain (US government work: Public Papers of the Presidents); via The American Presidency Project, UCSB"
YEARS = range(1982, 1990)


def list_year(f: Fetcher, year: int) -> list[str]:
    links: list[str] = []
    page = 0
    while True:
        url = (f"{CATEGORY}?field_docs_start_date_time_value%5Bvalue%5D%5Bdate%5D={year}"
               f"&items_per_page=60&page={page}")
        text = f.get_text(url)
        found = re.findall(r'href="(/documents/[^"?#]+)"', text)
        found = [x for x in found if "/app-categories/" not in x and "/documents/" in x
                 and x not in ("/documents/presidential-documents-archive-guidebook",
                               "/documents/category-attributes")]
        new = [x for x in dict.fromkeys(found) if x not in links]
        if not new:
            break
        links.extend(new)
        if not re.search(rf"[?&;]page={page + 1}(?!\d)", text):
            break
        page += 1
    return links


def parse_doc(text: str) -> dict:
    def grab(pat):
        m = re.search(pat, text, re.S)
        return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""
    speaker = grab(r'<h3 class="diet-title">(.*?)</h3>')
    title = grab(r'<div class="field-ds-doc-title">\s*<h1>(.*?)</h1>')
    m = re.search(r'content="(\d{4}-\d{2}-\d{2})T[^"]*" class="date-display-single"', text)
    date = m.group(1) if m else ""
    m = re.search(r'<div class="field-docs-content">(.*?)</div>', text, re.S)
    content = m.group(1).strip() if m else ""
    m = re.search(r'https://www\.presidency\.ucsb\.edu/node/(\d+)', text)
    node = m.group(1) if m else ""
    return {"speaker": speaker, "title": title, "date": date, "content": content, "node": node}


def main():
    out = RAW / VOICE
    out.mkdir(parents=True, exist_ok=True)
    man = load_manifest(VOICE)
    man["source"] = "The American Presidency Project, UCSB: " + CATEGORY
    f = Fetcher()
    for year in YEARS:
        links = list_year(f, year)
        print(f"{year}: {len(links)} listed", flush=True)
        for path in links:
            slug = path.rsplit("/", 1)[-1]
            if slug in man["items"] or slug in man.get("skipped", {}):
                continue
            url = BASE + path
            d = parse_doc(f.get_text(url))
            if "Reagan" not in d["speaker"] or not d["content"]:
                man.setdefault("skipped", {})[slug] = {"url": url, "speaker": d["speaker"],
                                                       "title": d["title"]}
                save_manifest(VOICE, man)
                continue
            fn = f"{d['date']}_{slug}.html"
            write_atomic(out / fn, d["content"])
            man["items"][slug] = {"file": fn, "url": url, "title": d["title"], "date": d["date"],
                                  "speaker": d["speaker"], "license": LICENSE,
                                  "ucsb_node": d["node"]}
            save_manifest(VOICE, man)
            check_budget(VOICE)
        print(f"  total saved so far: {len(man['items'])}", flush=True)
    print(f"done: {len(man['items'])} items, {f.requests} requests")


if __name__ == "__main__":
    main()
