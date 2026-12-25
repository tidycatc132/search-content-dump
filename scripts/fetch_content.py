#!/usr/bin/env python3
"""Fetch the pages in index/<set>/pages.csv and save their readable text.

Usage: python3 scripts/fetch_content.py finance-topics --out /path/outside/the/repo [--limit 20] [--retry-failed]
Needs: pip install trafilatura pypdf

This repository is public and the pages are other people's copyrighted work, so the full text goes to --out,
never into the repo. The repo only gets fetch_status, word_count and content_file. Each file is markdown with a
small metadata header (PDFs are kept too, next to their extracted text). robots.txt is respected, and a page that blocks the request is recorded, not worked around.
"""
import argparse
import csv
import json
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import trafilatura
from pypdf import PdfReader

from common import _OPENER, ROOT, now_iso

AGENT = "content-index-research/1.0"
SKIP = {"youtube.com", "youtu.be", "reddit.com", "linkedin.com", "quora.com"}  # not articles; need their own capture method
MIN_WORDS = 150
MAX_BYTES = 15_000_000


def get(url: str, timeout: int = 20) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "text/html,application/pdf;q=0.9,*/*;q=0.5"})
    with _OPENER.open(req, timeout=timeout) as resp:
        return resp.read(MAX_BYTES), resp.headers.get_content_type()


def robots_for(host: str) -> RobotFileParser | None:
    rp = RobotFileParser()
    try:
        rp.parse(get(f"https://{host}/robots.txt", 10)[0].decode("utf-8", "replace").splitlines())
        return rp
    except Exception:
        return None  # no readable robots.txt means no stated limits


def save(row: dict, out: Path, text: str, data: dict, status: str) -> dict:
    words = len(text.split())
    if words < MIN_WORDS:
        return {"fetch_status": "too_little_text", "word_count": words, "content_file": ""}
    meta = {"page_id": row["page_id"], "url": row["url"], "title": data.get("title") or row["title"],
            "author": data.get("author") or row["author"], "published": data.get("date"), "site": data.get("sitename"),
            "topics": row["topics"], "why": row["why"], "fetched_at": now_iso(), "word_count": words}
    name = f"{row['page_id']}.md"
    header = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in meta.items())
    (out / name).write_text(f"---\n{header}\n---\n\n{text}\n")
    return {"fetch_status": status, "word_count": words, "content_file": name}


def fetch(row: dict, robots: RobotFileParser | None, out: Path) -> dict:
    url, result = row["url"], {"fetch_status": "", "word_count": "", "content_file": ""}
    if robots and not robots.can_fetch(AGENT, url):
        return {**result, "fetch_status": "robots_disallowed"}
    try:
        body, ctype = get(url)
    except urllib.error.HTTPError as e:
        return {**result, "fetch_status": f"http_{e.code}"}
    except Exception as e:
        return {**result, "fetch_status": "host_not_allowed" if "403" in str(e) else "unreachable"}
    if ctype == "application/pdf" or body[:5] == b"%PDF-":
        (out / f"{row['page_id']}.pdf").write_bytes(body)
        try:
            text = "\n\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(body)).pages)
        except Exception:
            text = ""
        return save(row, out, text, {}, "ok_pdf")
    extracted = trafilatura.extract(body, url=url, output_format="json", with_metadata=True, include_tables=True)
    data = json.loads(extracted) if extracted else {}
    text = trafilatura.extract(body, url=url, output_format="markdown", include_tables=True) or ""
    return save(row, out, text, data, "ok")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--retry-failed", action="store_true")
    args = ap.parse_args()
    if args.out.resolve().is_relative_to(ROOT):
        ap.error("--out must be outside this public repository")
    args.out.mkdir(parents=True, exist_ok=True)
    path = ROOT / "index" / args.name / "pages.csv"
    rows = list(csv.DictReader(open(path)))
    todo = [r for r in rows if r["fetch_status"] in ("", "host_not_allowed") or (args.retry_failed and not r["fetch_status"].startswith("ok"))]
    todo = todo[:args.limit]
    by_host = defaultdict(list)
    for r in todo:
        if any(r["domain"] == s or r["domain"].endswith("." + s) for s in SKIP):
            r["fetch_status"] = "skipped_not_article"
        else:
            by_host[urlsplit(r["url"]).netloc].append(r)

    def run_host(item):  # one page at a time per site, many sites at once
        host, pages = item
        robots = robots_for(host)
        for r in pages:
            r.update(fetch(r, robots, args.out))

    with ThreadPoolExecutor(16) as ex:
        list(ex.map(run_host, by_host.items()))
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, rows[0].keys(), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    counts = defaultdict(int)
    for r in todo:
        counts[r["fetch_status"]] += 1
    print(dict(sorted(counts.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
