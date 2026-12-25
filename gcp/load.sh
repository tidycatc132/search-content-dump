#!/usr/bin/env bash
# Loads one content index from Cloud Storage into BigQuery.
# Usage, in Cloud Shell: bash gcp/load.sh finance-topics YOUR_BUCKET
# Expects the page files in gs://YOUR_BUCKET/finance-topics/ and the page list in index/finance-topics/pages.csv.
set -euo pipefail
name=${1:?index name, for example finance-topics}
bucket=${2:?bucket name, without gs://}
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/content"

gcloud storage cp --recursive "gs://$bucket/$name/*" "$work/content/"
python3 -m venv "$work/venv" && "$work/venv/bin/pip" install -q pypdf
"$work/venv/bin/python" "$here/prepare_content.py" "$name" --content "$work/content" --out "$work/out"
[ -s "$work/out/chunks.jsonl" ] || { echo "No page text found, so nothing was loaded."; exit 1; }

for t in pages chunks; do
  bq --location=US load --replace --source_format=NEWLINE_DELIMITED_JSON \
    "content_index.${t}_staging" "$work/out/$t.jsonl" "$work/out/$t.schema.json"
done
bq --location=US query --use_legacy_sql=false < "$here/merge.sql"
echo "Loaded. Embeddings fill in over the next few minutes."
