#!/usr/bin/env python3
"""Resolve citation links that are still redirects (e.g. Gemini's vertexaisearch links) in a records.jsonl, in place.

Usage: python3 scripts/resolve_links.py runs/<run-id>/records.jsonl
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from common import domain, resolve_redirect


def main(path: str) -> None:
    recs = [json.loads(l) for l in open(path) if l.strip()]
    todo = [c for r in recs for c in r.get("citations") or [] if c.get("resolved") is False]
    with ThreadPoolExecutor(8) as ex:
        urls = list(ex.map(lambda c: resolve_redirect(c["url"]), todo))
    fixed = 0
    for c, url in zip(todo, urls):
        if "vertexaisearch" not in url:
            c["url"], c["domain"], c["resolved"] = url, domain(url), True
            fixed += 1
    with open(path, "w") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{fixed} of {len(todo)} links resolved")


if __name__ == "__main__":
    main(sys.argv[1])
