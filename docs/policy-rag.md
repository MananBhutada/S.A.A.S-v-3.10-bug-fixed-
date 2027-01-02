# Policy RAG and ward-level simulation

## Collections
The retrieval API keeps three corpora separate: `grap` (Indian law and the Delhi-NCR CAQM GRAP schedule), `pgrap` (the S.A.A.S. proposed predictive simulation policy), and `international` (country-specific laws and policy practices for comparison).

## Endpoints
- `GET /api/policies/collections` — collection metadata.
- `GET /api/policies/retrieve?collection=grap&q=construction%20dust&ward=Narela` — deterministic lexical retrieval with source metadata.
- `GET /api/policies/pgrap/simulate` — evaluate all currently loaded wards using the experimental thresholds.
- `GET /api/policies/pgrap/simulate/{ward_id}` — evaluate one ward.

## Predictive thresholds
The existing P-GRAP engine has thresholds 100/200/300/400. This separate proposal shifts them 50 points earlier: 50/150/250/350. This does not modify `03_Governance/p_grap_logic.py` or `04_Bridge/config.json`. The forecast P90 is used; missing forecast data is reported as unavailable rather than replaced by current AQI.

## Safety and jurisdiction
GRAP is specifically a Delhi-NCR response schedule. The India collection contains summaries of central statutes/rules and standards that require verification against current official gazettes. International documents remain labelled with their home jurisdiction and cannot be treated as Indian law. WHO guidelines are health guidance, not binding legislation. All recommendations are simulation outputs: no enforcement, public notification, school closure, traffic restriction, industrial shutdown or device actuation is performed. Human approval by the competent authority is required.

## Retrieval design
Current retrieval is transparent deterministic token-overlap ranking (no external vector DB, embeddings, LLM or API dependency). Each hit carries an ID, title, jurisdiction, legal status, summary and source URL. This is a safe first pipeline; later versions can add chunking, embeddings, reranking, source-version tracking and document ingestion without changing these API contracts.
