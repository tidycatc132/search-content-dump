#!/usr/bin/env python3
"""Send the prompt set to the Gemini API with Google Search grounding and write run records.

Usage:
  python3 scripts/capture_gemini.py --run 2026-12-20-pilot --industry accounting-finance \
      [--model gemini-flash-latest] [--thinking-level low] [--ask-search] [--repeat 1] [--only af-001]

Grounding metadata exposes the exact Google searches Gemini ran (webSearchQueries),
which is the fan-out. Grounding links are vertexaisearch redirects; they are resolved
to the real page URL so the index can use them.
"""
import argparse

from common import api_key, append_record, domain, load_prompts, now_iso, post_json, resolve_redirect, save_raw

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
ASK_SEARCH = "Always run Google Search before answering, and base the answer on the pages you find."


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--industry", required=True)
    ap.add_argument("--model", default="gemini-flash-latest")
    ap.add_argument("--thinking-level", default=None,
                    help="Gemini 3+ thinking level (minimal, low, medium, high); omit for the model default")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--variant", default="default", help="label added to record ids when one run holds several Gemini settings")
    ap.add_argument("--ask-search", action="store_true",
                    help="add a system instruction asking Gemini to search first (it can still skip; there is no hard switch)")
    args = ap.parse_args()

    for p in load_prompts(args.industry, args.only):
        body = {
            "contents": [{"role": "user", "parts": [{"text": p["prompt_text"]}]}],
            "tools": [{"google_search": {}}],
        }
        if args.ask_search:
            body["systemInstruction"] = {"parts": [{"text": ASK_SEARCH}]}
        if args.thinking_level:
            body["generationConfig"] = {"thinkingConfig": {"thinkingLevel": args.thinking_level}}
        captured_at = now_iso()
        resp = post_json(URL.format(model=args.model), body, {"x-goog-api-key": api_key("GEMINI_API_KEY")})
        raw = save_raw(args.run, f"gemini-api-{args.variant}_{p['prompt_id']}_r{args.repeat}.json", {"request": body, "response": resp})

        cand = (resp.get("candidates") or [{}])[0]
        text = "".join(part.get("text", "") for part in (cand.get("content") or {}).get("parts", []))
        gm = cand.get("groundingMetadata") or {}
        citations = []
        for chunk in gm.get("groundingChunks", []):
            web = chunk.get("web") or {}
            if not web.get("uri"):
                continue
            url = resolve_redirect(web["uri"])
            resolved = "vertexaisearch" not in url
            citations.append({"position": len(citations) + 1, "url": url,
                              # Gemini's chunk title is the source domain; use it when the redirect can't be followed
                              "domain": domain(url) if resolved else (web.get("title") or domain(url)),
                              "title": web.get("title"), "resolved": resolved})

        append_record(args.run, {
            "record_id": f"{args.run}/{p['prompt_id']}/gemini-{args.variant}/{args.repeat}",
            "run_id": args.run, "prompt_id": p["prompt_id"], "prompt_text": p["prompt_text"],
            "platform": "gemini", "repeat": args.repeat, "captured_at": captured_at,
            "capture": {"method": "llm_api", "tool": "Gemini API + google_search grounding",
                        "tool_task_id": resp.get("responseId"), "raw_path": raw},
            "variables": {
                "model": resp.get("modelVersion") or args.model, "model_mode": "api",
                "thinking_level": args.thinking_level or "model default", "web_search": "auto",  # Gemini has no hard switch; --ask-search shows up in system_prompt
                "fan_out_queries": gm.get("webSearchQueries") or [], "logged_in": False, "account_label": "api",
                "personalization": {"memory_on": False, "custom_instructions": False, "search_history_on": False,
                                    "prior_turns_in_chat": 0, "notes": "API call, no Gemini app personalization"},
                "location": {"country": None, "region": None, "city": None, "source": "ip"},
                "language": "en", "device": "api", "app_surface": "api", "plan_tier": "api",
                "temperature": None, "system_prompt": ASK_SEARCH if args.ask_search else None,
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
