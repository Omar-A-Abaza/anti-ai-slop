"""Collect Aaron Swartz's blog Raw Thought (aaronsw.com/weblog).

Post list = the full archive page (2005-2012) plus the older numbered posts
(2002-2005) linked from the "Older posts" archive page.
aaronsw.com refuses TLS (https) from here, so plain http is used; if the site is
down entirely, the script falls back to the Internet Archive's Wayback copy.

License, quoted from http://www.aaronsw.com/ (footer):
  "Original articles on this site are CC BY-NC-SA licensed unless otherwise stated."
  (BY-NC-SA links to https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode)

Resume-safe. Respects robots.txt (some posts are disallowed there and are skipped).

Run: ~/miniforge3/envs/anti-ai-slop/bin/python src/slop/data/collect_swartz.py
"""
from __future__ import annotations

import html
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import RAW, Fetcher, check_budget, load_manifest, save_manifest, write_atomic  # noqa: E402

VOICE = "swartz"
BASE = "http://www.aaronsw.com/weblog/"
WAYBACK = "https://web.archive.org/web/2013id_/"
LICENSE = ("CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode); "
           "site footer at http://www.aaronsw.com/: \"Original articles on this site are CC "
           "BY-NC-SA licensed unless otherwise stated.\"")
SKIP_SLUGS = {"about", "fullarchive", "archive", "./", ""}


def fetch(f: Fetcher, url: str) -> tuple[str, str]:
    try:
        return f.get_text(url), url
    except PermissionError:
        raise
    except Exception as e:  # site down / TLS trouble: use the Wayback copy
        wb = WAYBACK + url
        print(f"  live fetch failed ({e}); trying {wb}", flush=True)
        return f.get_text(wb), wb


def posted_date(text: str) -> str:
    m = re.search(r'<p class="posted">\s*(?:<a[^>]*>)?\s*(?:posted\s+)?([A-Z][a-z]+\s+\d+,\s*\d{4})', text)
    if not m:
        return ""
    return datetime.strptime(re.sub(r"\s+", " ", m.group(1)), "%B %d, %Y").strftime("%Y-%m-%d")


def list_posts(f: Fetcher) -> list[dict]:
    posts: dict[str, dict] = {}
    text, _ = fetch(f, BASE + "fullarchive")
    for slug, title, date in re.findall(
            r'<p><a href="([^"/:#]+)">(.*?)</a>\s*\(([A-Z][a-z]+\s+\d+,\s*\d{4})\)</p>', text):
        posts[slug] = {"slug": slug, "title": title, "date": date}
    text, _ = fetch(f, BASE + "archive")
    for slug, title in re.findall(r'<a href="(\d{6})">(.*?)</a>', text):
        posts.setdefault(slug, {"slug": slug, "title": title, "date": ""})
    for p in posts.values():
        p["title"] = html.unescape(re.sub(r"<[^>]+>", "", p["title"])).strip()
        if p["date"]:
            p["date"] = datetime.strptime(re.sub(r"\s+", " ", p["date"]), "%B %d, %Y").strftime("%Y-%m-%d")
    return [p for p in posts.values() if p["slug"] not in SKIP_SLUGS]


def main():
    out = RAW / VOICE
    out.mkdir(parents=True, exist_ok=True)
    man = load_manifest(VOICE)
    man["source"] = BASE + "fullarchive"
    man["license_statement"] = {
        "quote": "Original articles on this site are CC BY-NC-SA licensed unless otherwise stated.",
        "url": "http://www.aaronsw.com/",
        "license_link": "https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode"}
    for slug, it in man["items"].items():  # backfill dates of older numbered posts
        if not it.get("date") and (out / it["file"]).exists():
            it["date"] = posted_date((out / it["file"]).read_text(encoding="utf-8", errors="replace"))
    save_manifest(VOICE, man)
    f = Fetcher()
    posts = list_posts(f)
    print(f"{len(posts)} posts listed", flush=True)
    for p in posts:
        slug = p["slug"]
        fn = f"{slug}.html"
        if slug in man["items"] and (out / fn).exists():
            continue
        if slug in man.get("skipped", {}):
            continue
        try:
            text, got = fetch(f, BASE + slug)
        except PermissionError as e:
            man.setdefault("skipped", {})[slug] = {"title": p["title"], "reason": str(e)}
            save_manifest(VOICE, man)
            continue
        except Exception as e:
            man.setdefault("skipped", {})[slug] = {"title": p["title"], "reason": f"fetch failed: {e}"}
            save_manifest(VOICE, man)
            continue
        date = p["date"] or posted_date(text)
        write_atomic(out / fn, text)
        man["items"][slug] = {"file": fn, "url": BASE + slug, "fetched_from": got,
                              "title": p["title"], "date": date, "license": LICENSE}
        save_manifest(VOICE, man)
        check_budget(VOICE)
    print(f"done: {len(man['items'])} posts, {len(man.get('skipped', {}))} skipped, {f.requests} requests")


if __name__ == "__main__":
    main()
