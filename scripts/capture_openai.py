#!/usr/bin/env python3
"""Send the prompt set to OpenAI's Responses API with web search and write run records.

Usage:
  python3 scripts/capture_openai.py --run 2026-12-20-pilot --industry accounting-finance \
      [--model gpt-5] [--effort medium] [--country US] [--repeat 1] [--only af-001 af-002]

The API is the closest controllable stand-in for ChatGPT: it records the exact model,
reasoning effort and every web search the model ran (the fan-out). It is not the
consumer app, so memory, custom instructions and app-side routing are absent; the
record says so in its variables.
"""
import argparse

from common import api_key, append_record, domain, load_prompts, now_iso, post_json, save_raw

URL = "https://api.openai.com/v1/responses"


def parse(resp: dict) -> tuple[str, list[str], list[dict], list[dict]]:
    text_parts, fan_out, citations, searched = [], [], [], []
    for item in resp.get("output", []):
        if item.get("type") == "web_search_call":
            action = item.get("action") or {}
            if action.get("query"):
                fan_out.append(action["query"])
            for q in action.get("queries") or []:
                if q not in fan_out:
                    fan_out.append(q)
            for s in action.get("sources") or []:
                if s.get("url"):
                    searched.append({"url": s["url"], "domain": domain(s["url"])})
        elif item.get("type") == "message":
            for c in item.get("content", []):
                if c.get("type") != "output_text":
                    continue
                text_parts.append(c.get("text", ""))
                for a in c.get("annotations", []):
                    if a.get("type") == "url_citation" and a.get("url"):
                        url = a["url"].replace("?utm_source=openai", "").replace("&utm_source=openai", "")
                        if all(x["url"] != url for x in citations):
                            citations.append({"position": len(citations) + 1, "url": url,
                                              "domain": domain(url), "title": a.get("title")})
    return "\n".join(text_parts), fan_out, citations, searched


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--industry", required=True)
    ap.add_argument("--model", default="gpt-5.5")
    ap.add_argument("--effort", default="medium", help="reasoning effort: minimal, low, medium, high")
    ap.add_argument("--country", default="US")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--search", choices=["auto", "forced"], default="auto",
                    help="auto lets the model decide whether to search (like ChatGPT); forced requires a search")
    args = ap.parse_args()

    for p in load_prompts(args.industry, args.only):
        body = {
            "model": args.model,
            "input": p["prompt_text"],
            "tools": [{"type": "web_search", "user_location": {"type": "approximate", "country": args.country}}],
            "tool_choice": "required" if args.search == "forced" else "auto",
            "reasoning": {"effort": args.effort},
            "include": ["web_search_call.action.sources"],
        }
        captured_at = now_iso()
        resp = post_json(URL, body, {"Authorization": f"Bearer {api_key('OPENAI_API_KEY')}"})
        raw = save_raw(args.run, f"chatgpt-api-{args.search}_{p['prompt_id']}_r{args.repeat}.json", {"request": body, "response": resp})
        text, fan_out, citations, searched = parse(resp)
        append_record(args.run, {
            "record_id": f"{args.run}/{p['prompt_id']}/chatgpt-{args.search}/{args.repeat}",
            "run_id": args.run, "prompt_id": p["prompt_id"], "prompt_text": p["prompt_text"],
            "platform": "chatgpt", "repeat": args.repeat, "captured_at": captured_at,
            "capture": {"method": "llm_api", "tool": "OpenAI Responses API + web_search", "tool_task_id": resp.get("id"), "raw_path": raw},
            "variables": {
                "model": resp.get("model"), "model_mode": "api", "thinking_level": args.effort,
                "web_search": args.search, "fan_out_queries": fan_out, "logged_in": False, "account_label": "api",
                "personalization": {"memory_on": False, "custom_instructions": False, "search_history_on": False,
                                    "prior_turns_in_chat": 0, "notes": "API call, no ChatGPT app personalization"},
                "location": {"country": args.country, "region": None, "city": None, "source": "explicit"},
                "language": "en", "device": "api", "app_surface": "api", "plan_tier": "api",
                "temperature": None, "system_prompt": None,
                "other": {"usage": resp.get("usage"), "sources_searched": searched},
            },
            "answer": {"present": bool(text), "text": text, "word_count": len(text.split()),
                       "brands_mentioned": None, "format_notes": None},
            "citations": citations, "organic_results": None, "notes": None,
        })
        print(f"{p['prompt_id']}: {len(fan_out)} searches, {len(citations)} citations")


if __name__ == "__main__":
    main()
