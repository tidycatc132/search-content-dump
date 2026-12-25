# 2026-12-25 finance topics run

Purpose: find pages to collect for 10 finance topics. This is a source-finding run, not a platform comparison.

| Source | What ran | Notes |
|---|---|---|
| ChatGPT | 30 queries, gpt-5.5, search forced, medium effort | all 30 searched |
| Gemini (default) | 30 queries, gemini-3.8-flash | searched on 0 of 30, so no citations |
| Gemini (search-asked) | same 30, with a system instruction asking it to search first | searched on 12 of 30; Gemini has no hard switch |
| Web search | 19 of the 20 short queries, first 10 results | `web_search.csv`; a general web search, **not Google rankings**. Hand-trimmed: country and tracking duplicates, LinkedIn profiles and most mirror sites were left out |
| Expert pages | 10 topics, 15 pages each, gpt-5.5 with search | `experts/`; author and credentials are as reported by the model, not yet checked against the pages |

Not captured: Google AI Overviews and Google organic rankings, because the SE Ranking account had 0 units left on
2026-12-25. Google positions in the index come from the 2026-12-20 runs and cover only prompts that overlap these topics
(tax planning, bookkeeping, auditing, budgeting and financial advisory; none of the corporate finance topics).
