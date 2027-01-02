# search-content-dump

Research repo for two goals:

1. **Compare AI answers across platforms.** Send the same prompt to ChatGPT, Gemini, Google AI Mode and Google AI Overviews (more later), record each answer with every variable that could explain a difference, and note what differs.
2. **Build industry content indexes.** Collect the pages those answers cite (and the top organic results next to them) into a per-industry index, then pull the page content.

The first industry is **accounting/finance**. The locked core prompt set is `prompts/finding-accountant.csv`: 24 prompts about finding a bookkeeper or accountant for personal or business use. Local-intent ("near me") queries are out of scope for it and will be studied separately.

## Layout

```
schema/run-record.schema.json   one record = one prompt x one platform x one repeat
prompts/<industry>.csv          the prompt set, with stable ids (af-001 ...)
runs/<run-id>/
  README.md                     what was run, how, and what was missing
  records.jsonl                 one run record per line (see schema)
  raw/                          untouched tool output, for re-parsing later
  comparison.md                 the differences noted for this run
index/<industry>/sources.csv    every cited/top URL, deduped, with which prompts and platforms surfaced it
scripts/                        helpers to validate and roll up records
```

## Content database (Google Cloud)

`gcp/` puts collected page text into BigQuery for search by meaning. Page text stays in a private bucket, never in this repo.

```
bq query --use_legacy_sql=false < gcp/create_tables.sql     # once
bash gcp/load.sh finance-topics YOUR_BUCKET                 # after each collection; safe to rerun
```

- `content_index.pages`: one row per page, from the `pages.csv` collected alongside the page files
- `content_index.chunks`: one row per passage (up to 300 words, split at headings); BigQuery fills in the embeddings

## Variables recorded per answer

Every record has a `variables` block. Unknown values are `null`, never guessed.

| Variable | Why it matters |
|---|---|
| `capture.method` | An API answer, a logged-out browser and a logged-in app can all differ for the same prompt |
| `model`, `model_mode` | Platforms route to different models (Auto vs Thinking, Flash vs Pro) |
| `thinking_level` | Reasoning effort changes length, sources and conclusions |
| `web_search` | Whether the answer was grounded in a live search |
| `fan_out_queries` | The sub-queries the platform ran; the main driver of which pages get cited |
| `logged_in`, `personalization` | Memory, custom instructions, search history, earlier turns in the chat |
| `location`, `language`, `device`, `app_surface` | Google answers in particular change by geo and device |
| `plan_tier`, `temperature`, `system_prompt` | Free vs paid tiers and API settings |
| `repeat` | The same prompt run twice in a row can differ; repeats measure that noise |
| `other` | Anything new we discover goes here, then gets promoted to a named field |

## Scripts

```
python3 scripts/validate.py runs/2026-12-20-pilot/records.jsonl
python3 scripts/build_index.py accounting-finance
python3 scripts/collect_experts.py --run 2026-12-25-finance-topics --industry finance-topics
python3 scripts/build_content_index.py finance-topics
python3 scripts/fetch_content.py finance-topics --out /path/outside/the/repo
```

## Content indexes

`prompts/finance-topics.csv` holds 30 topic queries (10 finance topics, 3 each), separate from the locked core set.
`index/finance-topics/pages.csv` lists the pages worth collecting for them and why each qualified: cited by an AI answer,
in Google's top 10, in a general web search's first 10, or written by an expert (low bar: practitioner, academic,
professional body, regulator or specialist firm). The full page text is other people's copyrighted work, so it is
stored outside this public repo; the index only records whether it was fetched, its length and its file name.

