#!/usr/bin/env python3
"""Roll every run's citations and organic results for one industry into index/<industry>/sources.csv.

Usage: python3 scripts/build_index.py accounting-finance

A prompt belongs to the industry when its id appears in prompts/<industry>.csv.
One row per URL: how often it was cited by an AI answer, how often it ranked in
the organic top 10, which platforms and prompts surfaced it, and its best position.
The `fetched` column is left for the content-collection step to fill.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent.parent


def norm(url: str) -> str:
    """Drop fragments (incl. Google's #:~:text= highlights) and trailing slashes."""
    p = urlsplit(url.strip())
    path = p.path.rstrip("/") or "/"
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), path, p.query, ""))


def domain(url: str) -> str:
    host = urlsplit(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def main(industry: str) -> None:
    prompt_ids = {r["prompt_id"] for r in csv.DictReader(open(ROOT / "prompts" / f"{industry}.csv"))}
    rows = defaultdict(lambda: {
        "cited": 0, "organic": 0, "platforms": set(), "prompts": set(),
        "best_cited_pos": None, "best_organic_pos": None, "title": "",
    })

    for f in sorted((ROOT / "runs").glob("*/records.jsonl")):
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec["prompt_id"] not in prompt_ids:
                continue
            for c in rec.get("citations") or []:
                r = rows[norm(c["url"])]
                r["cited"] += 1
                r["platforms"].add(rec["platform"])
                r["prompts"].add(rec["prompt_id"])
                r["title"] = r["title"] or (c.get("title") or "")
                pos = c["position"]
                r["best_cited_pos"] = pos if r["best_cited_pos"] is None else min(r["best_cited_pos"], pos)
            for o in rec.get("organic_results") or []:
                if o["position"] > 10:
                    continue
                r = rows[norm(o["url"])]
                r["organic"] += 1
                r["prompts"].add(rec["prompt_id"])
                r["title"] = r["title"] or (o.get("title") or "")
                pos = o["position"]
                r["best_organic_pos"] = pos if r["best_organic_pos"] is None else min(r["best_organic_pos"], pos)

    out_dir = ROOT / "index" / industry
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "sources.csv"
    ordered = sorted(rows.items(), key=lambda kv: (-kv[1]["cited"], -kv[1]["organic"], kv[0]))
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["url", "domain", "title", "times_cited", "times_organic_top10", "best_cited_position",
                    "best_organic_position", "platforms", "prompt_ids", "fetched"])
        for url, r in ordered:
            w.writerow([url, domain(url), r["title"], r["cited"], r["organic"], r["best_cited_pos"] or "",
                        r["best_organic_pos"] or "", ";".join(sorted(r["platforms"])),
                        ";".join(sorted(r["prompts"])), ""])
    print(f"{len(rows)} URLs -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1])
