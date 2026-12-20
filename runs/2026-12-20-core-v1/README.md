# Run 2026-12-20-core-v1

Prompt set: `prompts/finding-accountant.csv` (fa-001 to fa-024, the locked core set), 1 repeat each.

| Platform | Method | Settings | Status |
|---|---|---|---|
| Google AI Overviews | SE Ranking SERP API, advanced | US (Google Ads geo 2840), English, desktop, signed out, pws=0 | 23/24 captured 23:34-23:45 UTC; fa-022 still processing at SE Ranking |
| ChatGPT | OpenAI Responses API + web_search | gpt-5.5-2026-04-23, reasoning medium, US; search `auto` and `forced` | 48/48 captured |
| Gemini | Gemini API + Google Search grounding | | waiting on the API key header fix |
| Google AI Mode | no official API | | not started |

Raw files for fa-004, fa-006 and fa-010 AI Overviews are reduced copies (AI Overview text shortened, organic top 10 only), because SE Ranking returned them in a form that could not be saved whole.
