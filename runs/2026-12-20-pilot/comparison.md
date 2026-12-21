# Pilot comparison notes (2026-12-20)

Captured: Google AI Overviews (10) and ChatGPT via the OpenAI API (gpt-5.5-2026-04-23, medium reasoning), 10 with search left to the model (`auto`) and 10 with search required (`forced`). Gemini waits on its API key header being fixed. AI Mode has no official API yet.

## Google AI Overviews (SE Ranking, US, English, desktop, signed out, pws=0)

- An AI Overview appeared for **all 10** prompts, always at the top of the page. Answers ran 340 to 465 words.
- **28 of 30** cited sources also rank in the organic top 10 of the same page. The two exceptions are YouTube videos (af-001, af-003). For these prompts the AI Overview mostly re-cites the top organic results.
- The source mix by type:
  - Government: irs.gov is cited 5 times across 4 tax prompts (af-002, af-007, af-008, af-009); michigan.gov once (af-010).
  - Software and bank brands: Intuit (QuickBooks, TurboTax) 4 times, plus Chase, PNC, U.S. Bank, Navy Federal, Schwab, Vanguard, NetSuite, Rippling.
  - Forums and video: reddit.com twice (af-003, af-005), youtube.com twice (af-001, af-003).
  - Publishers: Investopedia, PCMag, BDC; small firms bpa.tax and taxstra.com for the CPA pricing prompt (af-005).
- af-001 (best accounting software) also showed shopping results next to the AI Overview, and the answer named QuickBooks as best overall.

## Known limits of this capture

- SE Ranking returned exactly 3 sources per AI Overview. That is likely the visible source cards only, not the full expanded source list, so citation counts here understate what Google cites.
- No model name, thinking level or fan-out queries are exposed for AI Overviews; those fields are null.
- One repeat per prompt, so run-to-run variance is not measured yet.

## ChatGPT via OpenAI API (gpt-5.5, reasoning effort medium, US)

- **Search is not a given.** With search left to the model, it answered af-003 (CPA vs bookkeeper) and af-004 (EBITDA) from memory, with no citations. In a test run a few minutes earlier, af-004 also skipped search; in the forced run its only "search" was a calculator call. Whether a prompt triggers search is itself a variable to track.
- **Fan-out is heavy and steered to official sources.** Searches per prompt ranged from 0 to 12 (auto) and 1 to 8 (forced). The model adds the year ("2026"), "official", form and publication numbers ("Publication 535", "1040-ES") and even `site:irs.gov` operators to its own queries.
- **Very different sources from Google.** ChatGPT cites government and vendor pages far more: irs.gov on 6 of 10 prompts, FTC and CFPB for credit card debt, the vendors' own pricing pages for accounting software. Only 3 of its 66 citations (auto + forced) also rank in Google's organic top 10 for the same query, and at most one domain per prompt overlaps with the AI Overview's sources.
- **No forums or video.** Reddit and YouTube, which AI Overviews cited 4 times, never appear in ChatGPT's citations.
- **Answers are longer.** 247 to 1,059 words (auto) vs 340 to 465 for AI Overviews.
- **Odd source to check:** af-001 forced cited `unmasked.goodfriends.workers.dev`, which looks like a proxy or scraped copy rather than an original publisher.
- Auto and forced runs of the same prompt differ in search count and sources, so single runs understate variance; repeats are needed.

## Gemini via Gemini API (gemini-3.8-flash, default and high thinking, run 2026-12-21)

- Gemini searched on only 1 of the 10 pilot prompts (af-005, CPA cost for small business taxes), in both thinking modes. The other 9 were answered with no search and no sources.
- For af-005 it cited small CPA firms and blogs (bluecloudcpa.com, fraimcpa.com, usenino.com, taxstra.com, timcpa.com, lendingvalley.com); taxstra.com and bpa.tax also appear in the AI Overview for this prompt.
- Average answer length: 682 words (default), 736 (high thinking).
