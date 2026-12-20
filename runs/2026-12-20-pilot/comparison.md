# Pilot comparison notes (2026-12-20)

Only Google AI Overviews are captured so far. ChatGPT and Gemini wait on API keys; AI Mode has no official API yet.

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
