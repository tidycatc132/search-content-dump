#!/usr/bin/env python3
"""Turn SE Ranking advanced SERP results (JSON files) into AI Overview run records.

Usage:
  python3 scripts/import_seranking_serp.py --run 2026-12-20-pilot --industry accounting-finance \
      --task-ids 360498970 ... -- raw1.json raw2.json ...

Each file is the response of getSerpTaskAdvancedResults for one query. The query is
matched to a prompt by its exact text. The raw file is copied into runs/<run>/raw/.
Pass --task-ids in the same order as the files to record SE Ranking's task id.
"""
import argparse
import json

from common import append_record, domain, load_prompts, save_raw

COUNTRY_BY_ADS_GEO = {2840: "US"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--industry", required=True)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--task-ids", nargs="*", default=[])
    ap.add_argument("--country", default="US")
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()

    prompts = {p["prompt_text"].lower(): p for p in load_prompts(args.industry)}
    for i, path in enumerate(args.files):
        d = json.load(open(path))
        meta = d["request_metadata"]
        p = prompts[meta["keyword"].lower()]
        raw = save_raw(args.run, f"google-aio-seranking_{p['prompt_id']}_r{args.repeat}.json", d)

        aio = next((it for it in d["items"] if it["type"] == "ai_overview"), None)
        citations = []
        if aio:
            for s in aio.get("sources") or []:
                citations.append({"position": len(citations) + 1, "url": s["url"], "domain": domain(s["url"]),
                                  "title": s.get("title")})
        organic = [{"position": it["rank_group"], "url": it["url"], "domain": domain(it["url"]),
                    "title": it.get("title")}
                   for it in d["items"] if it["type"] == "organic"]
        top10 = {o["url"].rstrip("/") for o in organic if o["position"] <= 10}
        for c in citations:
            c["also_in_organic_top10"] = c["url"].split("#")[0].rstrip("/") in top10

        text = aio["overview"].strip() if aio else None
        append_record(args.run, {
            "record_id": f"{args.run}/{p['prompt_id']}/google_ai_overview/{args.repeat}",
            "run_id": args.run, "prompt_id": p["prompt_id"], "prompt_text": meta["keyword"],
            "platform": "google_ai_overview", "repeat": args.repeat,
            "captured_at": meta["crawled_at"].replace(" ", "T") + "+00:00",
            "capture": {"method": "serp_api", "tool": "SE Ranking SERP API (advanced)",
                        "tool_task_id": args.task_ids[i] if i < len(args.task_ids) else None, "raw_path": raw},
            "variables": {
                "model": None, "model_mode": None, "thinking_level": None, "web_search": "forced",
                "fan_out_queries": None, "logged_in": False, "account_label": None,
                "personalization": {"memory_on": False, "custom_instructions": False, "search_history_on": False,
                                    "prior_turns_in_chat": 0, "notes": "pws=0 (personalized search off)"},
                "location": {"country": args.country, "region": None, "city": None, "source": "google_ads_geo"},
                "language": meta.get("language_code"), "device": meta.get("device"), "app_surface": "web",
                "plan_tier": None, "temperature": None, "system_prompt": None,
                "other": {"serp_url": meta.get("serp_url"), "serp_features": d["summary"].get("SERP_features"),
                          "aio_position": aio.get("position") if aio else None},
            },
            "answer": {"present": bool(aio), "text": text, "word_count": len(text.split()) if text else 0,
                       "brands_mentioned": None, "format_notes": None},
            "citations": citations, "organic_results": organic, "notes": None,
        })
        print(f"{p['prompt_id']}: AIO={'yes' if aio else 'no'}, {len(citations)} sources, {len(organic)} organic")


if __name__ == "__main__":
    main()
