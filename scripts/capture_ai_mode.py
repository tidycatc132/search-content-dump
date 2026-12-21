#!/usr/bin/env python3
"""Send the prompt set to Google AI Mode through DataForSEO's AI Mode SERP API and write run records.

Usage:
  python3 scripts/capture_ai_mode.py --run 2026-12-20-core-v1 --industry finding-accountant \
      [--location-code 2840] [--language en] [--device desktop] [--repeat 1] [--only fa-001]

Auth: DataForSEO uses HTTP Basic auth. Save it as a network secret for api.dataforseo.com,
header Authorization, value "Basic <base64 of login:password>". The placeholder sent here
is swapped for it by the environment proxy.

The raw response is saved untouched, so the parser below can be improved and re-run later.
"""
import argparse

from common import append_record, domain, load_prompts, now_iso, post_json, save_raw

URL = "https://api.dataforseo.com/v3/serp/google/ai_mode/live/advanced"


def collect_text(node) -> list[str]:
    """Gather answer text from an AI Mode item, whatever nesting DataForSEO uses."""
    out = []
    if isinstance(node, dict):
        for key in ("markdown", "text"):
            if isinstance(node.get(key), str) and node[key].strip():
                out.append(node[key].strip())
                break
        else:
            for v in node.values():
                if isinstance(v, (dict, list)):
                    out += collect_text(v)
    elif isinstance(node, list):
        for v in node:
            out += collect_text(v)
    return out


def collect_refs(node) -> list[dict]:
    refs = []
    if isinstance(node, dict):
        for r in node.get("references") or []:
            if isinstance(r, dict) and r.get("url"):
                refs.append(r)
        for k, v in node.items():
            if k != "references" and isinstance(v, (dict, list)):
                refs += collect_refs(v)
    elif isinstance(node, list):
        for v in node:
            refs += collect_refs(v)
    return refs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--industry", required=True)
    ap.add_argument("--location-code", type=int, default=2840, help="Google Ads geo id; 2840 = United States")
    ap.add_argument("--language", default="en")
    ap.add_argument("--device", default="desktop")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()

    for p in load_prompts(args.industry, args.only):
        body = [{"keyword": p["prompt_text"], "location_code": args.location_code,
                 "language_code": args.language, "device": args.device}]
        captured_at = now_iso()
        resp = post_json(URL, body, {"Authorization": "Basic proxy-supplied-key"})
        raw = save_raw(args.run, f"google-ai-mode-dataforseo_{p['prompt_id']}_r{args.repeat}.json",
                       {"request": body, "response": resp})
        task = (resp.get("tasks") or [{}])[0]
        if task.get("status_code") != 20000:
            print(f"{p['prompt_id']}: task error {task.get('status_code')} {task.get('status_message')}")
            continue
        result = (task.get("result") or [{}])[0]
        items = result.get("items") or []
        ai_items = [it for it in items if it.get("type") in ("ai_mode", "ai_overview")] or items

        text = "\n".join(collect_text(ai_items)) or None
        citations, seen = [], set()
        for r in collect_refs(ai_items):
            url = r["url"].split("#:~:text=")[0]
            if url in seen:
                continue
            seen.add(url)
            citations.append({"position": len(citations) + 1, "url": url, "domain": domain(url),
                              "title": r.get("title") or r.get("source")})

        append_record(args.run, {
            "record_id": f"{args.run}/{p['prompt_id']}/google_ai_mode/{args.repeat}",
            "run_id": args.run, "prompt_id": p["prompt_id"], "prompt_text": p["prompt_text"],
            "platform": "google_ai_mode", "repeat": args.repeat, "captured_at": captured_at,
            "capture": {"method": "serp_api", "tool": "DataForSEO Google AI Mode SERP API (live/advanced)",
                        "tool_task_id": task.get("id"), "raw_path": raw},
            "variables": {
                "model": None, "model_mode": None, "thinking_level": None, "web_search": "forced",
                "fan_out_queries": None, "logged_in": False, "account_label": None,
                "personalization": {"memory_on": False, "custom_instructions": False, "search_history_on": False,
                                    "prior_turns_in_chat": 0, "notes": "signed-out SERP API fetch"},
                "location": {"country": "US" if args.location_code == 2840 else None, "region": None, "city": None,
                             "source": "google_ads_geo"},
                "language": args.language, "device": args.device, "app_surface": "web",
                "plan_tier": None, "temperature": None, "system_prompt": None,
                "other": {"check_url": result.get("check_url"), "item_types": sorted({it.get("type") for it in items}),
                          "cost_usd": resp.get("cost")},
            },
            "answer": {"present": bool(text), "text": text, "word_count": len(text.split()) if text else 0,
                       "brands_mentioned": None, "format_notes": None},
            "citations": citations, "organic_results": None, "notes": None,
        })
        print(f"{p['prompt_id']}: answer={'yes' if text else 'no'}, {len(citations)} sources, cost ${resp.get('cost')}")


if __name__ == "__main__":
    main()
