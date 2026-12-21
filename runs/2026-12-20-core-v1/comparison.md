# Core set comparison notes (2026-12-20)

24 prompts about finding a bookkeeper or accountant. Captured: Google AI Overviews (24 of 24) and ChatGPT via the OpenAI API (gpt-5.5, medium reasoning, search left to the model and search required). Gemini and AI Mode not yet.

## Headline differences

1. **ChatGPT and Google cite almost entirely different pages.** Only 6 of ChatGPT's 169 citations (both modes) rank in Google's organic top 10 for the same query. AI Overviews, by contrast, mostly cite the top 10: 52 of 60 sources.
2. **ChatGPT leans on the IRS; Google leans on Reddit and publishers.** irs.gov (plus irs.treasury.gov and taxpayeradvocate.irs.gov) makes up about half of ChatGPT's citations (44 of 90 in auto mode). AI Overviews cite irs.gov 9 times but also Reddit 6 times, Forbes 3, TurboTax 3. ChatGPT never cited Reddit.
3. **Some AI Overviews cite nothing.** fa-012 (financial advisor who also does taxes), fa-019 ($300k LLC, bookkeeper or accountant) and fa-023 (startup: fractional CFO vs firm vs bookkeeper) got long, first-person AI Overviews ("I would choose...") with zero sources. All three are conversational, advice-seeking prompts. fa-022 (restaurant books) also opened in the first person ("I would hire a specialized restaurant bookkeeping firm") but did cite 4 sources. This is a pattern to watch: Google answering like a chatbot, sometimes without attribution.
4. **Conversational prompts get longer AI Overviews.** Short search queries averaged about 320 words; conversational prompts often ran 550 to 740. The three shortest (113 to 147 words) were "best online tax accountant", "how to find a good tax accountant" and the "recommend online services" prompt.
5. **ChatGPT sometimes skips search.** In auto mode it answered fa-013 (how to hire a bookkeeper) and fa-018 (QuickBooks certified bookkeeper) with no search and no citations.
6. **Brand and list prompts trigger the most fan-out.** fa-016 (best outsourced bookkeeping) ran 14 searches, fa-020 (best online bookkeeping services) 14 auto and 18 forced, fa-010 (online services to connect with a tax accountant) 12. Informational prompts usually ran 1 to 4.
7. **Forced search does not mean more searching.** With search required, ChatGPT usually ran fewer searches than when it chose to search on its own (often a single query), and cited fewer pages (79 vs 90).

## Brands named in AI Overviews for "best" prompts

- fa-004 best online tax accountant: Taxhub (top pick), TurboTax Live, H&R Block, TaxAct, FreeTaxUSA.
- fa-010 recommend online services: TurboTax Expert Full Service, H&R Block Virtual, Taxhub, TaxAct Xpert.
- fa-016 best outsourced bookkeeping: QuickBooks Live, Pilot, Burkland Associates, inDinero, Ignite Spot, Fincent, Zeni, Bench, Merritt.
- fa-020 best online bookkeeping services: Bookkeeper360 and QuickBooks Live lead.

ChatGPT cited vendor sites directly for these (bookkeeper360, merrittbookkeeping, pilot, xendoo, bench, kruzeconsulting).

## Things to check

- `tollbit.forbes.com` appears twice in ChatGPT citations. TollBit is a paid-access gateway publishers use for AI crawlers, so ChatGPT may be reading Forbes through a licensing proxy rather than the public page.
- SE Ranking's data usually shows 3 sources per AI Overview (4 for fa-022), so these counts likely understate what Google cites.

## Gemini via Gemini API (gemini-flash-latest, which resolved to gemini-3.8-flash; Google Search grounding on, model decides whether to search)

Run 2026-12-21 about 15:50 UTC, twice: with the model's default thinking and with thinking level `high`.

- **Gemini rarely searches.** With default thinking it searched on only 2 of 24 core prompts (fa-003 CPA cost, fa-015 bookkeeper cost). With high thinking it searched on 6 of 24 (adding fa-004 best online tax accountant, fa-016 best outsourced bookkeeping, fa-018 QuickBooks certified bookkeeper, fa-020 best online bookkeeping services). Everything else was answered from the model's own knowledge with no sources. Higher thinking means more searching here, the opposite of what forced search did to ChatGPT.
- **Search is not stable run to run.** In a test call a few minutes before the main run, fa-004 with default thinking ran 2 searches and cited 7 sources; in the main run the same prompt and settings ran none.
- **It searches for prices and "best" lists.** Every searched prompt is about cost, rankings or certifications. Advice prompts (how to choose, red flags, CPA vs bookkeeper) never triggered search.
- **Its sources are small firms and blogs, not the IRS.** Cited domains are mostly small CPA and bookkeeping firms and comparison blogs (bluecloudcpa.com, fraimcpa.com, usenino.com, taxstra.com, countsure.com, misparbooks.com, ambersbookkeeping.com). Gemini cited irs.gov zero times, while it was ChatGPT's top source. Its fan-out queries are close rewrites of the prompt, sometimes adding "2024 2025", unlike ChatGPT's "official" and `site:irs.gov` steering.
- **Many sources per answer.** When it searched, it cited 7 to 16 pages.
- **Closer to Google than ChatGPT is, but not close.** 24 of Gemini's 95 citations (25%) rank in Google's organic top 10 for the same query, vs 52 of 60 (87%) for AI Overviews and 6 of 169 (4%) for ChatGPT.
- **Longest answers.** Average 674 words (default) and 764 (high thinking), vs 634 for ChatGPT and 433 for AI Overviews.
- **Overlap with AI Overviews.** taxstra.com and bpa.tax appear in both Gemini and AI Overviews for the CPA-cost prompts; reddit.com shows up in Gemini (high thinking) and AI Overviews but never in ChatGPT.

Gemini's source links are Google redirect links (vertexaisearch.cloud.google.com); `scripts/resolve_links.py` has resolved all of them to the real page URLs.
