#!/usr/bin/env python3
"""Check every line of a records.jsonl against schema/run-record.schema.json.

Usage: python3 scripts/validate.py runs/<run-id>/records.jsonl
Uses the `jsonschema` package if installed, otherwise checks required keys only.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "schema" / "run-record.schema.json").read_text())


def main(path: str) -> int:
    try:
        import jsonschema  # type: ignore
        validator = jsonschema.Draft202012Validator(SCHEMA)
    except ImportError:
        validator = None
        print("jsonschema not installed: checking required keys only")

    errors = 0
    count = 0
    for n, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        count += 1
        rec = json.loads(line)
        if validator:
            for err in validator.iter_errors(rec):
                errors += 1
                print(f"line {n}: {'/'.join(map(str, err.path))}: {err.message}")
        else:
            missing = [k for k in SCHEMA["required"] if k not in rec]
            if missing:
                errors += 1
                print(f"line {n}: missing {missing}")
    print(f"{count} records, {errors} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
