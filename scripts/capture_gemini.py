#!/usr/bin/env python3
"""Send the prompt set to the Gemini API with Google Search grounding and write run records.

Usage:
  python3 scripts/capture_gemini.py --run 2026-12-20-pilot --industry accounting-finance \
      [--model gemini-2.5-flash] [--thinking-budget -1] [--repeat 1] [--only af-001]

Grounding metadata exposes the exact Google searches Gemini ran (webSearchQueries),
which is the fan-out. Grounding links are vertexaisearch redirects; they are resolved
to the real page URL so the index can use them.
"""
import argparse

from common import api_key, append_record, domain, load_prompts, now_iso, post_json, resolve_redirect, save_raw

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--industry", required=True)
    ap.add_argument("--model", default="gemini-2.5-flash")
    ap.add_argument("--thinking-budget", type=int, default=-1, help="-1 = dynamic, 0 = off (Flash only), else tokens")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()

    for p in load_prompts(args.industry, args.only):
        body = {
            "contents": [{"role": "user", "parts": [{"text": p["prompt_text"]}]}],
            "tools": [{"google_search": {}}],
            "generationConfig": {"thinkingConfig": {"thinkingBudget": args.thinking_budget, "includeThoughts": False}},
        }
        captured_at = now_iso()
        resp = post_json(URL.format(model=args.model), body, {"x-goog-api-key": api_key("GEMINI_API_KEY")})
        raw = save_raw(args.run, f"gemini-api_{p['prompt_id']}_r{args.repeat}.json", {"request": body, "response": resp})

        cand = (resp.get("candidates") or [{}])[0]
        text = "".join(part.get("text", "") for part in (cand.get("content") or {}).get("parts", []))
        gm = cand.get("groundingMetadata") or {}
        citations = []
        for chunk in gm.get("groundingChunks", []):
            web = chunk.get("web") or {}
            if not web.get("uri"):
                continue
            url = resolve_redirect(web["uri"])
            citations.append({"position": len(citations) + 1, "url": url, "domain": domain(url),
                              "title": web.get("title")})

        append_record(args.run, {
            "record_id": f"{args.run}/{p['prompt_id']}/gemini/{args.repeat}",
            "run_id": args.run, "prompt_id": p["prompt_id"], "prompt_text": p["prompt_text"],
            "platform": "gemini", "repeat": args.repeat, "captured_at": captured_at,
            "capture": {"method": "llm_api", "tool": "Gemini API + google_search grounding",
                        "tool_task_id": resp.get("responseId"), "raw_path": raw},
            "variables": {
                "model": resp.get("modelVersion") or args.model, "model_mode": "api",
                "thinking_level": f"budget={args.thinking_budget}", "web_search": "auto",
                "fan_out_queries": gm.get("webSearchQueries") or [], "logged_in": False, "account_label": "api",
                "personalization": {"memory_on": False, "custom_instructions": False, "search_history_on": False,
                                    "prior_turns_in_chat": 0, "notes": "API call, no Gemini app personalization"},
                "location": {"country": None, "region": None, "city": None, "source": "ip"},
                "language": "en", "device": "api", "app_surface": "api", "plan_tier": "api",
                "temperature": None, "system_prompt": None,
                "other": {"usage": resp.get("usageMetadata"),
                          "grounding_supports": len(gm.get("groundingSupports", []))},
            },
            "answer": {"present": bool(text), "text": text, "word_count": len(text.split()),
                       "brands_mentioned": None, "format_notes": None},
            "citations": citations, "organic_results": None, "notes": None,
        })
        print(f"{p['prompt_id']}: {len(gm.get('webSearchQueries') or [])} searches, {len(citations)} citations")


if __name__ == "__main__":
    main()
