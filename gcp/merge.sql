-- Moves freshly loaded rows from the staging tables into the real ones. Safe to run again:
-- unchanged passages are left alone, so they are not embedded twice.
MERGE content_index.pages t
USING content_index.pages_staging s
ON t.page_key = s.page_key
WHEN MATCHED THEN UPDATE SET
  url = s.url, domain = s.domain, title = s.title, author = s.author, published = s.published,
  category = s.category, topics = s.topics, why = s.why, score = s.score, ai_platforms = s.ai_platforms,
  times_cited = s.times_cited, best_google_position = s.best_google_position,
  best_search_position = s.best_search_position, credentials = s.credentials, organization = s.organization,
  expert_type = s.expert_type, prompt_ids = s.prompt_ids, fetched_at = s.fetched_at,
  word_count = s.word_count, content_file = s.content_file
WHEN NOT MATCHED THEN INSERT ROW;

-- A re-collected page can be shorter than before: drop its leftover passages.
DELETE FROM content_index.chunks
WHERE page_key IN (SELECT page_key FROM content_index.chunks_staging)
  AND chunk_id NOT IN (SELECT chunk_id FROM content_index.chunks_staging);

MERGE content_index.chunks t
USING content_index.chunks_staging s
ON t.chunk_id = s.chunk_id
WHEN MATCHED AND t.row_hash != s.row_hash THEN UPDATE SET
  url = s.url, domain = s.domain, title = s.title, heading = s.heading, category = s.category,
  topics = s.topics, why = s.why, position = s.position, content = s.content, row_hash = s.row_hash
WHEN NOT MATCHED THEN INSERT
  (chunk_id, page_key, index_name, url, domain, title, heading, category, topics, why, position, content, row_hash)
  VALUES (s.chunk_id, s.page_key, s.index_name, s.url, s.domain, s.title, s.heading, s.category, s.topics, s.why,
          s.position, s.content, s.row_hash);
