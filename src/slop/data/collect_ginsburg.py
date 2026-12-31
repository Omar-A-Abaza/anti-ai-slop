"""Collect Justice Ruth Bader Ginsburg's Supreme Court opinions (1993-2020)
from CourtListener (Free Law Project), REST API v4.

Court opinions are US government works / edicts of government: public domain.

The token is read from COURTLISTENER_TOKEN (environment variable, or the repo's
git-ignored .env file). It is never printed or written anywhere.

How it finds her opinions: CourtListener's author link covers only ~160 of her
Supreme Court opinions (most older cases are stored as one "combined" text for the
whole decision). So the search API is used to find every Supreme Court decision in
her tenure whose text names her as an opinion author (syllabus lines like
"GINSBURG, J., delivered the opinion" / "filed a dissenting opinion", or opinion
headers like "JUSTICE GINSBURG, dissenting."). For each decision, all its opinion
records are saved (one text field each); clean.py later keeps only her parts.

Optional: --dc-circuit also collects her D.C. Circuit opinions (1980-1993); only
needed if the Supreme Court text gives under ~150k clean words.

Rate: at most 1 request every 2 seconds. This account was throttled at 50 requests/hour
(2026-12-31), so search results are cached, author-linked opinions are fetched 20 per request,
and the rest one per request (~12 hours for all ~420);
when throttled the script waits as long as the server's Retry-After says. Resume-safe.

Run: ~/miniforge3/envs/anti-ai-slop/bin/python src/slop/data/collect_ginsburg.py [--dc-circuit]
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import REPO, RAW, Fetcher, check_budget, load_manifest, save_manifest, write_atomic  # noqa: E402

VOICE = "ginsburg"
API = "https://www.courtlistener.com/api/rest/v4/"
PERSON_ID = 1213  # CourtListener person id for Ruth Bader Ginsburg
LICENSE = "Public domain (US court opinions); text via CourtListener, Free Law Project"
TEXT_FIELDS = ["html_with_citations", "html_columbia", "html_lawbox", "xml_harvard", "html",
               "plain_text"]
SCOTUS_QUERY = " OR ".join([
    '"GINSBURG, J., delivered"', '"GINSBURG, J., filed"', '"GINSBURG, J., announced"',
    '"JUSTICE GINSBURG delivered"', '"JUSTICE GINSBURG, concurring"',
    '"JUSTICE GINSBURG, dissenting"', '"JUSTICE GINSBURG, with whom"',
    '"JUSTICE GINSBURG, concurring in"', '"JUSTICE GINSBURG, dissenting in"',
    '"Statement of JUSTICE GINSBURG"', '"Opinion of JUSTICE GINSBURG"',
])


def token() -> str:
    tok = os.environ.get("COURTLISTENER_TOKEN", "").strip()
    env = REPO / ".env"
    if not tok and env.exists():
        for line in env.read_text().splitlines():
            if line.strip().startswith("COURTLISTENER_TOKEN"):
                tok = line.split("=", 1)[1].strip().strip("'\"")
    if not tok:
        raise SystemExit("COURTLISTENER_TOKEN not set (env var or .env)")
    return tok


def search(f: Fetcher, court: str, after: str, before: str, q: str | None) -> list[dict]:
    """All search hits (one per decision), cached to disk so a rerun costs no requests."""
    cache = RAW / VOICE / f"search_{court}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    params = {"type": "o", "court": court, "filed_after": after, "filed_before": before,
              "order_by": "dateFiled asc"}
    if q:
        params["q"] = q
    url = API + "search/?" + urllib.parse.urlencode(params)
    hits = []
    while url:
        d = f.get_json(url, retries=6)
        for r in d["results"]:
            hits.append({k: r.get(k) for k in ("cluster_id", "caseName", "dateFiled", "citation",
                                               "absolute_url", "docketNumber")}
                        | {"opinions": [{k: o.get(k) for k in ("id", "type", "author_id",
                                                               "per_curiam", "joined_by_ids")}
                                        for o in r.get("opinions", [])]})
        url = d.get("next")
    write_atomic(cache, json.dumps(hits, ensure_ascii=False))
    return hits


def wanted_opinions(hit: dict) -> list[int]:
    """Which opinion records to download for one decision (to save API requests).

    - If some opinions are linked to her as author, take those.
    - Else, if there is a combined text of the whole decision, take only that
      (clean.py cuts her part out by the "JUSTICE GINSBURG ..." headers).
    - Else take all opinions of the decision.
    """
    ops = hit["opinions"]
    mine = [o["id"] for o in ops if o.get("author_id") == PERSON_ID]
    if mine:
        return mine
    combined = [o["id"] for o in ops if o.get("type") in ("combined-opinion", "010combined")]
    return combined[:1] or [o["id"] for o in ops]


OP_META = ["id", "type", "author_id", "author_str", "per_curiam", "joined_by_str", "ordering_key"]


def slim(o: dict) -> dict:
    """Keep the metadata and one text field (preferring structured HTML)."""
    text_field, text = "", ""
    for k in TEXT_FIELDS:
        if (o.get(k) or "").strip():
            text_field, text = k, o[k]
            break
    rec = {k: o.get(k) for k in OP_META}
    if rec["author_id"] is None and isinstance(o.get("author"), str):
        m = re.search(r"/people/(\d+)/", o["author"])
        rec["author_id"] = int(m.group(1)) if m else None
    return rec | {"text_field": text_field, "text": text}


def fields_param() -> str:
    return ",".join(["id", "cluster", "type", "author", "author_id", "author_str", "per_curiam",
                     "joined_by_str", "ordering_key"] + TEXT_FIELDS)


def save_decision(man: dict, h: dict, court: str, tag: str, ops: list[dict]):
    out = RAW / VOICE
    cid = str(h["cluster_id"])
    fn = f"{court}_{h['dateFiled']}_{cid}.json"
    rec = {"cluster_id": cid, "case_name": h.get("caseName"), "date": h.get("dateFiled"),
           "citation": h.get("citation"), "court": court, "opinions": ops}
    write_atomic(out / fn, json.dumps(rec, ensure_ascii=False))
    man["items"][cid] = {"file": fn, "url": "https://www.courtlistener.com" + h["absolute_url"],
                         "title": h.get("caseName"), "date": h.get("dateFiled"), "court": court,
                         "tag": tag, "license": LICENSE, "n_opinions": len(ops)}


def collect(f: Fetcher, man: dict, court: str, after: str, before: str, q: str | None, tag: str):
    """The API has no "id in (...)" filter, so:
    step 1: opinions linked to her as author, 20 per request (cheap);
    step 2: every other decision found by the search, one opinion per request."""
    out = RAW / VOICE
    hits = search(f, court, after, before, q)
    by_cluster = {str(h["cluster_id"]): h for h in hits}
    print(f"{court}: {len(hits)} decisions found", flush=True)

    def done(cid):
        return cid in man["items"] and (out / man["items"][cid]["file"]).exists()

    step1_key = f"step1_done_{court}"
    if not man.get(step1_key):
        grouped: dict[str, list[dict]] = {}
        url = (API + f"opinions/?author={PERSON_ID}&cluster__docket__court={court}"
               f"&fields={fields_param()}")
        while url:
            d = f.get_json(url, retries=6)
            for o in d["results"]:
                m = re.search(r"/clusters/(\d+)/", o.get("cluster") or "")
                if m:
                    grouped.setdefault(m.group(1), []).append(slim(o))
            url = d.get("next")
        n = 0
        for cid, ops in grouped.items():
            if cid in by_cluster and not done(cid):
                save_decision(man, by_cluster[cid], court, tag, ops)
                n += 1
        man[step1_key] = True
        save_manifest(VOICE, man)
        print(f"{court}: step 1 saved {n} decisions from {len(grouped)} author-linked ones",
              flush=True)

    todo = [h for h in hits if not done(str(h["cluster_id"]))]
    print(f"{court}: step 2, {len(todo)} decisions to fetch one by one", flush=True)
    for h in todo:
        ops = []
        for oid in wanted_opinions(h):
            ops.append(slim(f.get_json(API + f"opinions/{oid}/?fields={fields_param()}", retries=6)))
        save_decision(man, h, court, tag, ops)
        save_manifest(VOICE, man)
        check_budget(VOICE)
        if len(man["items"]) % 10 == 0:
            print(f"  {len(man['items'])} saved, {f.requests} requests", flush=True)
    print(f"{court}: {sum(1 for v in man['items'].values() if v['court'] == court)} saved",
          flush=True)


def main():
    (RAW / VOICE).mkdir(parents=True, exist_ok=True)
    man = load_manifest(VOICE)
    man["source"] = "CourtListener REST API v4 (https://www.courtlistener.com/help/api/rest/)"
    f = Fetcher(min_delay=2.0, check_robots=False,  # authenticated API, not crawling pages
                extra_headers={"Authorization": f"Token {token()}"})
    collect(f, man, "scotus", "1993-08-10", "2020-09-18", SCOTUS_QUERY, "scotus")
    if "--dc-circuit" in sys.argv:
        # D.C. Circuit 1980-1993
        # (untested) her D.C. Circuit opinions are not author-linked; Douglas Ginsburg also
        # sat there from 1986, so match her full name as printed in the reports.
        q = '"RUTH BADER GINSBURG" OR "RUTH B. GINSBURG" OR "R.B. GINSBURG"'

        collect(f, man, "cadc", "1980-06-01", "1993-08-10", q, "dc_circuit")
    print(f"done: {len(man['items'])} decisions, {f.requests} requests")


if __name__ == "__main__":
    main()
