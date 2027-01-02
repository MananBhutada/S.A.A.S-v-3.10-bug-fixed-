# Policy RAG: source ingestion, chunking and semantic retrieval

## What is implemented in this increment
- Local ingestion for PDF (optional pypdf), HTML, Markdown, TXT and JSON. No arbitrary URL fetches.
- Metadata sidecars record title, jurisdiction, legal status, authority, source URL, document type, language, version label and effective dates.
- SHA-256 content identity and immutable document versions. A changed source path deactivates its previous version for retrieval while preserving the historical record.
- Section-aware, paragraph/sentence-first chunking. Headings remain metadata; chunks are capped by configurable character budget and overlap only within the same section.
- SQLite index for source metadata and chunks. Optional normalized Sentence Transformers document/query embeddings; hybrid lexical+dense candidate ranking; optional CrossEncoder reranking.
- Explicit lexical fallback when the optional model package/model is unavailable. API responses report retrieval mode, reranker status, candidate count and index coverage.
- Ward history evidence endpoint reads actual `WardReading`, `PGRAPAction` and `Alert` records from the configured SQL database.

## Install and ingest

Core application remains lightweight. Semantic dependencies are opt-in:

```bash
pip install -r policy/requirements-rag.txt
```

Put source documents and metadata sidecars under `policy/sources/grap/`, `policy/sources/pgrap/`, or `policy/sources/international/`. See [source ingestion metadata guide](../policy/sources/README.md).

Ingest/re-ingest all files:

```bash
python -m services.policy_ingestion
```

The index is runtime data at `data/policy_rag_index.sqlite3` and is intentionally not committed. The first embedding ingestion loads the configured model from Hugging Face if it is not cached; plan model storage/network access in deployment. The API never downloads source documents. For a deployment that must be offline, pre-cache the selected models and ingest before deploying.

If sources were ingested without embeddings or the model changed:

```bash
python -c "from pathlib import Path; from services.policy_vector_index import reindex_embeddings; print(reindex_embeddings(Path('data/policy_rag_index.sqlite3')))"
```

Environment variables:
- `SAAS_POLICY_EMBED_MODEL` — default `sentence-transformers/all-MiniLM-L6-v2`.
- `SAAS_POLICY_RERANK_MODEL` — default `cross-encoder/ms-marco-MiniLM-L-6-v2`.

## Chunking design and limits
The default is 1,500 characters with 220 characters of within-section overlap. This is character-bounded rather than tokenizer-bounded, intentionally avoiding a mandatory model dependency during ingestion. It first respects Markdown/numbered section headings, then paragraph boundaries, then sentence boundaries; overlong single sentences are hard-split. Overlap is not carried across section headings. PDF extraction preserves page markers where text extraction is possible; scanned/image-only PDFs need OCR and are not silently treated as parsed legal text.

## Retrieval quality and legal accuracy
Retrieval is hybrid, not a legal truth engine. Dense vectors improve semantic recall; lexical ranking preserves exact statutory terms; the cross-encoder reorders a bounded candidate set. A result always carries the exact source path, SHA-256, source URL, jurisdiction, legal status, effective dates and document version. Use only primary/official source files and manually verify amendments, commencement, territorial scope and supersession. Unverified documents remain marked unverified. Similarity scores are ranking signals, not confidence that a legal proposition is correct.

If optional dependencies or models are unavailable, retrieval falls back to lexical matching and labels the mode. Do not describe a lexical-only response as semantic retrieval. Do not treat international instruments as Indian law or proposed P-GRAP as binding law.

## Ward history evidence
- `GET /api/policies/history/{ward_id}?days=30` — descriptive ward time series, stage aggregates, recorded interventions and alert counts.
- `GET /api/policies/retrieve?collection=grap&q=road%20dust&ward=Narela` — adds the selected ward's historical context when the persistent SQL index is available.
- `GET /api/policies/index/status` — active document/chunk/embedding coverage.

The history report calculates observed entry-to-exit AQI deltas only where recorded in `PGRAPAction`. These are not causal estimates: weather, seasonality, source mix, measurement gaps and concurrent interventions are not controlled. The checked-in bridge JSON is a stale demo snapshot, not a substitute for time-series DB history. If the DB contains no readings for a ward, the API explicitly reports `no_historical_rows`.

## Integration sequence
1. Verify each source document and sidecar.
2. Install optional RAG dependencies on the ingestion/runtime environment.
3. Run ingestion and check index status.
4. Query each collection and manually inspect returned passages and citations.
5. Compare retrieved recommendations with ward history before changing any simulation rule.
6. Only after a labelled offline evaluation set exists, tune chunk size, embedding model, candidate count and reranker.

No changes are made to the existing agent architecture, LLM, forecasting model/fallback, or statutory governance engine.
