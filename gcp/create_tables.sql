-- Creates the content database. Run once, in a project with billing turned on.
-- embeddinggemma-300m runs inside BigQuery, so no API, connection or key is needed.
CREATE SCHEMA IF NOT EXISTS content_index OPTIONS (location = 'US');

-- One row per collected page. page_key = index name + page id, because page ids repeat across indexes.
CREATE TABLE IF NOT EXISTS content_index.pages (
  page_key STRING NOT NULL,
  index_name STRING NOT NULL,
  page_id STRING NOT NULL,
  url STRING,
  domain STRING,
  title STRING,
  author STRING,
  published STRING,
  category STRING,
  topics ARRAY<STRING>,
  why ARRAY<STRING>,
  score INT64,
  ai_platforms ARRAY<STRING>,
  times_cited INT64,
  best_google_position INT64,
  best_search_position INT64,
  credentials STRING,
  organization STRING,
  expert_type STRING,
  prompt_ids ARRAY<STRING>,
  fetched_at TIMESTAMP,
  word_count INT64,
  content_file STRING
);

-- One row per passage. BigQuery fills in the embedding column by itself after rows arrive.
CREATE TABLE IF NOT EXISTS content_index.chunks (
  chunk_id STRING NOT NULL,
  page_key STRING NOT NULL,
  index_name STRING NOT NULL,
  url STRING,
  domain STRING,
  title STRING,
  heading STRING,
  category STRING,
  topics ARRAY<STRING>,
  why ARRAY<STRING>,
  position INT64,
  content STRING,
  row_hash STRING,
  embedding STRUCT<result ARRAY<FLOAT64>, status STRING>
    GENERATED ALWAYS AS (AI.EMBED(content, model => 'embeddinggemma-300m'))
    STORED OPTIONS (asynchronous = TRUE)
);
