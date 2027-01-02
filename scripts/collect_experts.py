#!/usr/bin/env python3
"""Find expert-written pages for each topic in a prompt set, using the OpenAI Responses API with web search.

Usage: python3 scripts/collect_experts.py --run 2026-12-25-finance-topics --industry finance-topics [--topic budgeting]

"Expert" uses a deliberately low bar: a named author or an organization whose job is this subject
(practitioner, credential holder, professor, professional body, regulator, specialist firm).
Writes runs/<run>/experts/<topic>.json. Each page keeps `in_search_sources`: whether the URL is one the
model's web search actually returned, so URLs it may have made up can be dropped.
"""
import argparse
import json

from common import ROOT, api_key, load_prompts, now_iso, post_json

URL = "https://api.openai.com/v1/responses"
FIELDS = {"url": "string", "title": "string", "author": "string", "credentials": "string", "organization": "string",
          "expert_type": "string"}
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["pages"],
    "properties": {"pages": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": list(FIELDS),
        "properties": {**{k: {"type": v} for k, v in FIELDS.items()},
                       "expert_type": {"type": "string", "enum": [
                           "practitioner", "academic", "professional_body", "regulator", "specialist_firm"]}},
    }}},
}
PROMPT = """Find 15 substantial, freely readable web pages about {topic} ({category}) written by industry experts.
The bar for expert is low: a named practitioner, credential holder (CPA, CFA, CFP, CIA, CTP), professor, professional
body, regulator or specialist firm. Prefer guides and articles with real substance over sales pages, forums and news.
Use at most 2 pages per domain and favour named individual authors. Run several searches.
Only list URLs you found in search. Leave author or credentials as an empty string when the page does not show them."""


def key(url: str) -> str:
    return url.split("#")[0].split("?")[0].rstrip("/").lower().replace("://www.", "://")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--industry", required=True)
    ap.add_argument("--topic")
    ap.add_argument("--model", default="gpt-5.5")
    args = ap.parse_args()
    topics = {p["topic"]: p["category"] for p in load_prompts(args.industry)}
    for topic, category in topics.items():
        if args.topic and topic != args.topic:
            continue
        body = {
            "model": args.model,
            "input": PROMPT.format(topic=topic.replace("_", " "), category=category.replace("_", " ")),
            "tools": [{"type": "web_search", "user_location": {"type": "approximate", "country": "US"}}],
            "tool_choice": "required", "reasoning": {"effort": "low"},
            "include": ["web_search_call.action.sources"],
            "text": {"format": {"type": "json_schema", "name": "pages", "strict": True, "schema": SCHEMA}},
        }
        captured_at = now_iso()
        resp = post_json(URL, body, {"Authorization": f"Bearer {api_key('OPENAI_API_KEY')}"})
        seen, text = set(), ""
        for item in resp.get("output", []):
            if item.get("type") == "web_search_call":
                action = item.get("action") or {}
                seen.update(key(s["url"]) for s in action.get("sources") or [] if s.get("url"))
                if action.get("url"):
                    seen.add(key(action["url"]))
            elif item.get("type") == "message":
                text += "".join(c.get("text", "") for c in item.get("content", []))
        pages = json.loads(text)["pages"]
        for p in pages:
            p["url"] = p["url"].replace("?utm_source=openai", "").replace("&utm_source=openai", "")
            p["in_search_sources"] = key(p["url"]) in seen
        out = ROOT / "runs" / args.run / "experts" / f"{topic}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"topic": topic, "category": category, "model": resp.get("model"),
                                   "captured_at": captured_at, "pages": pages}, indent=2, ensure_ascii=False) + "\n")
        print(f"{topic}: {len(pages)} pages, {sum(p['in_search_sources'] for p in pages)} confirmed in search results")


if __name__ == "__main__":
    main()
