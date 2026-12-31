"""Collect Theodore Roosevelt's own books from Project Gutenberg (plain-text UTF-8).

Lists titles from the Gutenberg author page (gutendex.com timed out on 2026-12-31),
keeps only books whose listed creator is exactly "Theodore Roosevelt" (sole author),
then applies a small exclusion list (anthologies, works about him, duplicates).
Each kept book gets a tag: formal (histories, essays, editorials, addresses,
autobiography), narrative (hunting / travel / outdoor), or letters.

Public domain in the US (published before 1931; Project Gutenberg licence for the files).
Resume-safe: already downloaded books are skipped.

Run: ~/miniforge3/envs/anti-ai-slop/bin/python src/slop/data/collect_roosevelt.py [--list]
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, Fetcher, check_budget, load_manifest, save_manifest, write_atomic  # noqa: E402

VOICE = "roosevelt"
AUTHOR_PAGE = "https://www.gutenberg.org/ebooks/author/729"
LICENSE = "Public domain in the USA (published before 1931); Project Gutenberg eBook"

# Title keywords -> tag. First match wins. Anything sole-authored but unmatched is
# tagged "formal" only if listed in FORMAL_HINTS, otherwise "other" (still kept).
NARRATIVE = ["hunting", "hunter", "ranch", "wilderness", "game trails", "outdoor", "open",
             "grisly", "wild", "trail", "camp", "big game", "rough riders", "life-histories",
             "african game", "through the brazilian"]
LETTERS = ["letters"]
FORMAL_HINTS = ["autobiography", "naval war", "winning of the west", "addresses", "americanism",
                "strenuous life", "state of the union", "essays", "editorials", "kansas city star",
                "history", "new york", "oliver cromwell", "thomas hart benton", "gouverneur morris",
                "american ideals", "realizable ideals", "progressive", "foes of our own household",
                "fear god", "great adventure", "new nationalism", "national strength",
                "citizenship", "speech", "message", "address", "papers", "works",
                "square deal", "world war", "american problems", "right of the people",
                "biological analogies"]

# Books by id to exclude even though the creator line is "Theodore Roosevelt":
# filled in after reviewing --list output (duplicates of multi-volume sets, etc.).
EXCLUDE_IDS: dict[int, str] = {
    36292: "Average Americans (1919) is by Theodore Roosevelt Jr., misfiled under his father",
    13891: "compilation (Messages and Papers of the Presidents supplement) overlapping the "
           "State of the Union and Presidential Addresses books; includes others' documents",
}


def tag_for(title: str) -> str:
    t = title.lower()
    if any(k in t for k in LETTERS):
        return "letters"
    if any(k in t for k in FORMAL_HINTS):
        return "formal"
    if any(k in t for k in NARRATIVE):
        return "narrative"
    return "other"


def list_books(f: Fetcher) -> list[dict]:
    books, start = [], 1
    while True:
        url = AUTHOR_PAGE + (f"?start_index={start}" if start > 1 else "")
        text = f.get_text(url)
        items = re.findall(r'<li class="booklink">(.*?)</li>', text, re.S)
        for it in items:
            m = re.search(r'href="/ebooks/(\d+)"', it)
            if not m:
                continue
            title = re.search(r'<span class="title">(.*?)</span>', it, re.S)
            sub = re.search(r'<span class="subtitle">(.*?)</span>', it, re.S)
            books.append({"id": int(m.group(1)),
                          "title": html.unescape(title.group(1)).strip() if title else "",
                          "creator": html.unescape(sub.group(1)).strip() if sub else ""})
        if f"start_index={start + 25}" in text and items:
            start += 25
        else:
            break
    return books


def main():
    out = RAW / VOICE
    out.mkdir(parents=True, exist_ok=True)
    f = Fetcher()
    books = list_books(f)
    man = load_manifest(VOICE)
    man["source"] = AUTHOR_PAGE
    man["excluded"] = {}
    keep = []
    for b in books:
        if b["creator"] != "Theodore Roosevelt":
            man["excluded"][str(b["id"])] = {"title": b["title"], "creator": b["creator"],
                                            "reason": "not solely authored by Roosevelt"}
        elif b["id"] in EXCLUDE_IDS:
            man["excluded"][str(b["id"])] = {"title": b["title"], "creator": b["creator"],
                                            "reason": EXCLUDE_IDS[b["id"]]}
        else:
            keep.append(b)
    if "--list" in sys.argv:
        for b in keep:
            print(f"KEEP {b['id']:>6} [{tag_for(b['title'])}] {b['title']}")
        for k, v in man["excluded"].items():
            print(f"SKIP {k:>6} {v['title']}  ({v['creator']}; {v['reason']})")
        return
    for b in keep:
        key = str(b["id"])
        fn = f"pg{b['id']}.txt"
        if key in man["items"] and (out / fn).exists():
            continue
        data = None
        for url in (f"https://www.gutenberg.org/cache/epub/{b['id']}/pg{b['id']}.txt",
                    f"https://www.gutenberg.org/ebooks/{b['id']}.txt.utf-8"):
            try:
                data = f.get(url)
                break
            except Exception as e:  # noqa: BLE001
                last = e
        if data is None:
            man["excluded"][key] = {"title": b["title"], "creator": b["creator"],
                                    "reason": f"no plain-text file on Gutenberg ({last})"}
            print(f"no text for {b['id']} {b['title']}", flush=True)
            continue
        write_atomic(out / fn, data)
        man["items"][key] = {"file": fn, "url": url, "page": f"https://www.gutenberg.org/ebooks/{b['id']}",
                             "title": b["title"], "date": "", "tag": tag_for(b["title"]),
                             "license": LICENSE}
        save_manifest(VOICE, man)
        check_budget(VOICE)
        print(f"saved {fn}  {b['title']}", flush=True)
    save_manifest(VOICE, man)
    print(f"done: {len(man['items'])} books, {f.requests} requests")


if __name__ == "__main__":
    main()
