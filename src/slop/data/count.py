"""Count the cleaned data: documents, chunks and words per voice and split.

Writes data/processed/stats.json and prints a small table.

Run: ~/miniforge3/envs/anti-ai-slop/bin/python src/slop/data/count.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PROCESSED, write_atomic  # noqa: E402

SPLITS = ("train", "validation", "test")


def main():
    stats = {}
    for vdir in sorted(p for p in PROCESSED.iterdir() if p.is_dir()):
        docs_path = vdir / "docs.json"
        if not docs_path.exists():
            continue
        docs = json.loads(docs_path.read_text())
        s = {"documents": 0, "chunks": 0, "words": 0, "raw_words": sum(d["raw_words"] for d in docs),
             "splits": {k: {"documents": 0, "chunks": 0, "words": 0} for k in SPLITS},
             "tags": {}}
        for split in SPLITS:
            f = vdir / f"{split}.jsonl"
            if not f.exists():
                continue
            ids = set()
            for line in f.open():
                r = json.loads(line)
                ids.add(r["doc_id"])
                sp = s["splits"][split]
                sp["chunks"] += 1
                sp["words"] += r["words"]
                t = s["tags"].setdefault(r["tag"], {"chunks": 0, "words": 0})
                t["chunks"] += 1
                t["words"] += r["words"]
            s["splits"][split]["documents"] = len(ids)
        for sp in s["splits"].values():
            s["documents"] += sp["documents"]
            s["chunks"] += sp["chunks"]
            s["words"] += sp["words"]
        stats[vdir.name] = s
    write_atomic(PROCESSED / "stats.json", json.dumps(stats, indent=1))
    hdr = f"{'voice':<10} {'docs':>6} {'chunks':>7} {'raw words':>10} {'clean words':>11} " \
          f"{'train':>9} {'val':>8} {'test':>8}"
    print(hdr)
    print("-" * len(hdr))
    for v, s in stats.items():
        sp = s["splits"]
        print(f"{v:<10} {s['documents']:>6} {s['chunks']:>7} {s['raw_words']:>10,} {s['words']:>11,} "
              f"{sp['train']['words']:>9,} {sp['validation']['words']:>8,} {sp['test']['words']:>8,}")


if __name__ == "__main__":
    main()
