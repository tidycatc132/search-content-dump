#!/usr/bin/env python3
"""Build index/<set>/pages.csv: one row per page worth collecting for a topic set, with why it qualified.

Usage: python3 scripts/build_content_index.py finance-topics

A page qualifies through any of these signals (see `why`):
  cited         an AI answer (ChatGPT, Gemini, AI Overviews) cited it
  google_top10  it ranked in Google's organic top 10 (from the earlier SE Ranking captures)
  search_top10  a general web search returned it in its first 10 results (NOT Google; a stand-in)
  expert        it was found as written by a practitioner, academic, professional body, regulator or specialist firm
Prompts from other sets that cover the same topics are pulled in through RELATED.
fetch_status, word_count and content_file are filled by scripts/fetch_content.py and kept on rebuild.
"""
import csv
import json
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

from common import ROOT, domain, load_prompts

RELATED = {"finance-topics": {
    "af-002": "tax_planning", "af-008": "tax_planning", "af-006": "bookkeeping", "af-009": "auditing",
    "af-010": "budgeting", "fa-013": "bookkeeping", "fa-014": "bookkeeping", "fa-012": "financial_advisory",
}}
FETCH_COLS = ["fetch_status", "word_count", "content_file"]
COLS = ["page_id", "url", "domain", "title", "category", "topics", "why", "score", "ai_platforms", "times_cited",
        "best_google_position", "best_search_position", "author", "credentials", "organization", "expert_type",
        "prompt_ids"] + FETCH_COLS


def clean(url: str) -> str:
    p = urlsplit(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(p.query)
                       if not k.startswith("utm_") and k not in {"srsltid", "gclid", "cid", "trk"}])
    return f"https://{p.netloc.lower().removesuffix(':443')}{p.path.rstrip('/') or '/'}" + (f"?{query}" if query else "")


def key(url: str) -> str:
    return clean(url).lower().replace("https://www.", "https://")


def main(name: str) -> None:
    prompts = {p["prompt_id"]: p for p in load_prompts(name)}
    category = {p["topic"]: p["category"] for p in prompts.values()}
    topic_of = {pid: p["topic"] for pid, p in prompts.items()} | RELATED.get(name, {})
    rows: dict[str, dict] = {}

    def row(url: str, title: str | None, topic: str) -> dict:
        r = rows.setdefault(key(url), {"url": clean(url), "title": "", "topics": set(), "why": set(), "platforms": set(),
                                       "cited": 0, "google": None, "search": None, "prompts": set(), "expert": {}})
        if title and title != domain(url) and not r["title"]:
            r["title"] = title.strip()
        r["topics"].add(topic)
        return r

    def best(old, new):
        return new if old is None else min(old, new)

    for f in sorted((ROOT / "runs").glob("*/records.jsonl")):
        for rec in map(json.loads, filter(str.strip, f.read_text().splitlines())):
            pid = rec["prompt_id"]
            if pid not in topic_of:
                continue
            for c in rec.get("citations") or []:
                if "vertexaisearch" in c["url"]:
                    continue
                r = row(c["url"], c.get("title"), topic_of[pid])
                r["why"].add("cited"); r["platforms"].add(rec["platform"]); r["cited"] += 1; r["prompts"].add(pid)
            for o in rec.get("organic_results") or []:
                if o["position"] <= 10:
                    r = row(o["url"], o.get("title"), topic_of[pid])
                    r["why"].add("google_top10"); r["google"] = best(r["google"], o["position"]); r["prompts"].add(pid)
    for f in sorted((ROOT / "runs").glob("*/web_search.csv")):
        for w in csv.DictReader(open(f)):
            if w["prompt_id"] in topic_of and int(w["position"]) <= 10:
                r = row(w["url"], w["title"], topic_of[w["prompt_id"]])
                r["why"].add("search_top10"); r["search"] = best(r["search"], int(w["position"])); r["prompts"].add(w["prompt_id"])
    for f in sorted((ROOT / "runs").glob("*/experts/*.json")):
        d = json.loads(f.read_text())
        if d["topic"] in category:
            for p in d["pages"]:
                if p["in_search_sources"]:
                    r = row(p["url"], p["title"], d["topic"])
                    r["why"].add("expert"); r["expert"] = r["expert"] or p

    out = ROOT / "index" / name / "pages.csv"
    old = {key(o["url"]): o for o in csv.DictReader(open(out))} if out.exists() else {}
    next_id = max((int(o["page_id"][1:]) for o in old.values()), default=0) + 1
    table = []
    for k, r in sorted(rows.items(), key=lambda kv: (-len(kv[1]["why"]), -kv[1]["cited"], kv[0])):
        if k in old:
            page_id = old[k]["page_id"]
        else:
            page_id, next_id = f"p{next_id:04d}", next_id + 1
        table.append({
            "page_id": page_id, "url": r["url"], "domain": domain(r["url"]), "title": r["title"],
            "category": ";".join(sorted({category[t] for t in r["topics"]})), "topics": ";".join(sorted(r["topics"])),
            "why": ";".join(sorted(r["why"])), "score": len(r["why"]) + len(r["platforms"]) - ("cited" in r["why"]),
            "ai_platforms": ";".join(sorted(r["platforms"])), "times_cited": r["cited"],
            "best_google_position": r["google"], "best_search_position": r["search"],
            **{c: r["expert"].get(c, "") for c in ("author", "credentials", "organization", "expert_type")},
            "prompt_ids": ";".join(sorted(r["prompts"])), **{c: old.get(k, {}).get(c, "") for c in FETCH_COLS},
        })
    table.sort(key=lambda t: (-t["score"], -t["times_cited"], t["page_id"]))
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, COLS, lineterminator="\n")
        w.writeheader(); w.writerows(table)
    print(f"{len(table)} pages, {len({t['domain'] for t in table})} domains -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1])
