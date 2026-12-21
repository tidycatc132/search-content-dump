# Run 2026-12-20-pilot

Prompt set: `prompts/accounting-finance.csv` (af-001 to af-010), 1 repeat each.

| Platform | Method | Settings | Status |
|---|---|---|---|
| Google AI Overviews | SE Ranking SERP API, advanced result type | US (Google Ads geo 2840), English, desktop, logged out | done: 10/10 captured 17:03-17:04 UTC, SE Ranking task ids 360498970 to 360498997 |
| ChatGPT | OpenAI Responses API + web_search (`scripts/capture_openai.py`) | gpt-5.5-2026-04-23, reasoning medium, US; search `auto` and `forced` | done: 20 records, 17:3x UTC |
| Gemini | Gemini API + Google Search grounding (`scripts/capture_gemini.py`) | gemini-flash-latest (= gemini-3.8-flash); thinking default and high; model decides whether to search | done 2026-12-21; source links not yet resolved |
| Google AI Mode | no official API; a SERP service such as SerpApi would be needed | | not started |
