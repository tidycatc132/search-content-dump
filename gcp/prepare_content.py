#!/usr/bin/env python3
"""Turn collected page files plus their pages.csv into load files for BigQuery.

Usage: python3 gcp/prepare_content.py finance-topics --content DIR --out DIR
Needs: pip install pypdf (only if DIR holds PDFs)

Reads <page_id>.md (metadata header, then markdown), or <page_id>.pdf where there is no .md. The page list is
pages.csv in DIR, or index/<set>/pages.csv in this repo when DIR has none. Writes pages.jsonl (every page in the index)
and chunks.jsonl (passages of the pages that have text), plus the two schema files `bq load` needs.
Keep DIR and --out outside this public repo: the text is other people's copyrighted work.
"""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_WORDS, MAX_CHARS = 300, 2400  # well inside the embedding model's 2,048-token limit
LISTS = {"topics", "why", "ai_platforms", "prompt_ids"}
INTS = {"score", "times_cited", "best_google_position", "best_search_position", "word_count", "position"}
PAGE_COLS = ["page_key", "index_name", "page_id", "url", "domain", "title", "author", "published", "category", "topics",
             "why", "score", "ai_platforms", "times_cited", "best_google_position", "best_search_position", "credentials",
             "organization", "expert_type", "prompt_ids", "fetched_at", "word_count", "content_file"]
CHUNK_COLS = ["chunk_id", "page_key", "index_name", "url", "domain", "title", "heading", "category", "topics", "why",
              "position", "content", "row_hash"]


def schema(cols: list[str]) -> list[dict]:
    def kind(c):
        return "INTEGER" if c in INTS else "TIMESTAMP" if c == "fetched_at" else "STRING"
    return [{"name": c, "type": kind(c), "mode": "REPEATED" if c in LISTS else "NULLABLE"} for c in cols]


def read_markdown(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m[1].splitlines():
        key, _, value = line.partition(": ")
        try:
            meta[key] = json.loads(value)
        except json.JSONDecodeError:
            meta[key] = value
    return meta, text[m.end():]


def read_pdf(path: Path) -> str:
    from pypdf import PdfReader
    return "\n\n".join(page.extract_text() or "" for page in PdfReader(path).pages)


def pieces(block: str):
    """Split one paragraph or table that is too long on its own, by lines first and then by words."""
    if len(block.split()) <= MAX_WORDS and len(block) <= MAX_CHARS:
        yield block
        return
    units = [u for line in block.splitlines() for u in ([line] if len(line) <= MAX_CHARS and len(line.split()) <= MAX_WORDS
                                                         else re.findall(r"\S{1,2400}", line))]
    joiner = "\n" if len(units) == len(block.splitlines()) else " "
    buf = []
    for u in units:
        trial = joiner.join(buf + [u])
        if buf and (len(trial) > MAX_CHARS or len(trial.split()) > MAX_WORDS):
            yield joiner.join(buf)
            buf = []
        buf.append(u)
    if buf:
        yield joiner.join(buf)


def too_long(parts: list[str]) -> bool:
    text = "\n\n".join(parts)
    return len(text) > MAX_CHARS or len(text.split()) > MAX_WORDS


def chunk(text: str):
    """Yield (heading, passage). Passages never cross a heading; a heading with no text of its own opens the next passage."""
    text = re.sub(r"\.{4,}", "...", text)  # dot leaders in tables of contents
    heading, buf, has_text = "", [], False
    for block in re.split(r"\n\s*\n|\n(?=#{1,6} )", text):
        block = block.strip()
        if not block:
            continue
        m = re.match(r"#{1,6} +(.+)", block)
        if m:
            if has_text:
                yield heading, "\n\n".join(buf)
                buf, has_text = [], False
            elif heading:
                if buf and too_long(buf + [heading]):
                    yield "", "\n\n".join(buf)
                    buf = []
                buf.append(heading)
            heading = m[1].strip(" #*")
            block = block[m.end():].strip()
            if not block:
                continue
        for piece in pieces(block):
            if buf and too_long(buf + [piece]):
                yield heading, "\n\n".join(buf)
                buf = []
            buf.append(piece)
            has_text = True
    if buf or heading and not has_text:
        yield heading, "\n\n".join(buf)


def typed(row: dict, cols: list[str]) -> dict:
    out = {}
    for c in cols:
        v = row.get(c)
        if c in LISTS:
            v = [x.strip() for x in v.split(";") if x.strip()] if isinstance(v, str) else (v or [])
        elif v in ("", None):
            v = None
        elif c in INTS:
            v = int(v)
        out[c] = v
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--content", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    for p in (args.content, args.out):
        if p.resolve().is_relative_to(ROOT):
            ap.error("--content and --out must be outside this public repository")
    args.out.mkdir(parents=True, exist_ok=True)
    pages, chunks, empty = [], [], []
    table = args.content / "pages.csv"
    if not table.exists():
        table = ROOT / "index" / args.name / "pages.csv"
    for row in csv.DictReader(open(table, encoding="utf-8")):
        row |= {"index_name": args.name, "page_key": f"{args.name}/{row['page_id']}"}
        md, pdf = (args.content / f"{row['page_id']}{ext}" for ext in (".md", ".pdf"))
        text = ""
        if md.exists():
            meta, text = read_markdown(md)
            row |= {k: meta[k] for k in ("title", "author", "published", "fetched_at", "word_count") if meta.get(k)}
            row["content_file"] = md.name
        elif pdf.exists():
            text = read_pdf(pdf)
            row |= {"word_count": len(text.split()), "content_file": pdf.name}
        pages.append(typed(row, PAGE_COLS))
        found = list(chunk(text))
        if row.get("content_file") and not found:
            empty.append(row["content_file"])
        for i, (heading, passage) in enumerate(found):
            c = row | {"chunk_id": f"{row['page_key']}#{i:04d}", "position": i, "heading": heading,
                       "content": " > ".join(x for x in (row["title"], heading) if x) + "\n\n" + passage}
            c = typed(c, CHUNK_COLS)
            c["row_hash"] = hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()
            chunks.append(c)
    for name, rows, cols in (("pages", pages, PAGE_COLS), ("chunks", chunks, CHUNK_COLS)):
        with open(args.out / f"{name}.jsonl", "w", encoding="utf-8") as fh:
            fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        (args.out / f"{name}.schema.json").write_text(json.dumps(schema(cols), indent=1))
    with_text = len({c["page_key"] for c in chunks})
    print(f"{len(pages)} pages in the index, {with_text} with text, {len(chunks)} passages")
    if empty:
        print(f"No readable text in {len(empty)} files (scanned PDFs?): {', '.join(empty[:10])}")


if __name__ == "__main__":
    main()
