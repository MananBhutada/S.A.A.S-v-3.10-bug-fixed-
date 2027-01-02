# Source document ingestion

Place verified source documents under one of:
- `policy/sources/grap/`
- `policy/sources/pgrap/`
- `policy/sources/international/`

Supported: PDF (requires optional pypdf), HTML, Markdown, TXT and JSON. The pipeline never downloads arbitrary URLs. Keep the original official file and its source URL in a sidecar named `filename.ext.meta.json`.

Example metadata:

```json
{
  "title": "Official document title",
  "jurisdiction": "India / Delhi-NCR",
  "legal_status": "official_current | amended | repealed | draft | guidance | unverified",
  "authority": "Issuing authority",
  "source_url": "https://official-authority.example/document",
  "document_type": "act | rule | direction | guideline | policy_plan",
  "language": "en",
  "version_label": "Gazette / direction / revision identifier",
  "effective_from": "YYYY-MM-DD",
  "effective_to": null
}
```

Do not mark a document current unless checked against the issuing authority's latest publication. The file's SHA-256, ingestion timestamp, version identity, source path and metadata are stored with each chunk. Changed files create a new immutable version and deactivate the prior version for retrieval.

Run:
```bash
python -m services.policy_ingestion
```

Install semantic support:
```bash
pip install -r policy/requirements-rag.txt
python -c "from pathlib import Path; from services.policy_vector_index import reindex_embeddings; print(reindex_embeddings(Path('data/policy_rag_index.sqlite3')))"
```

Without optional model dependencies, retrieval remains available as lexical fallback and explicitly reports that mode. No model is downloaded implicitly by the API. For a small policy corpus this SQLite index is adequate; migrate to a managed vector database only after measuring corpus size, concurrency and latency.
