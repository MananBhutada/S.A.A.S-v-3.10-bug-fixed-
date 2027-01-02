from pathlib import Path
import json,sys
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from services.policy_ingestion import chunk_document,extract_text
from services.policy_vector_index import upsert_document,search_chunks,connect

def test_chunking_respects_section_boundaries_and_size():
    text="# Section One\n\n"+"Dust control measures are important. "*70+"\n\n# Section Two\n\nVehicle measures."
    chunks=chunk_document(text,max_chars=500,overlap_chars=60)
    assert len(chunks)>2
    assert all(len(c["text"])<=500 for c in chunks)
    assert {c["section"] for c in chunks}=={"Section One","Section Two"}

def test_chunk_overlap_preserves_context_without_crossing_sections():
    text="# A\n\n"+"Alpha sentence. "*45+"\n\n# B\n\n"+"Beta sentence. "*45
    chunks=chunk_document(text,max_chars=350,overlap_chars=50)
    a=[c for c in chunks if c["section"]=="A"]
    b=[c for c in chunks if c["section"]=="B"]
    assert len(a)>1 and len(b)>1
    assert all("Beta" not in c["text"] for c in a)
    assert all("Alpha" not in c["text"] for c in b)

def test_versioned_index_and_lexical_retrieval(tmp_path):
    db=tmp_path/"index.sqlite3"
    record={"version_id":"v1","source_path":"policy/sources/grap/law.txt","content_sha256":"abc",
      "ingested_at":"2027-01-02T00:00:00+00:00","metadata":{"collection":"grap","title":"Dust Law",
      "jurisdiction":"India","legal_status":"official_current","authority":"Authority",
      "source_url":"https://example.org/law","version_label":"2027","effective_from":None,
      "effective_to":None,"document_type":"act","language":"en"},
      "chunks":[{"chunk_index":0,"section":"Dust","text":"Construction dust suppression and road sweeping."}]}
    upsert_document(record,db)
    result=search_chunks("construction dust", "grap", db, use_reranker=False)
    assert result["retrieval_mode"]=="lexical_fallback"
    assert result["results"][0]["title"]=="Dust Law"
    assert result["results"][0]["legal_status"]=="official_current"

def test_same_source_new_version_deactivates_old(tmp_path):
    db=tmp_path/"index.sqlite3"
    base={"source_path":"policy/sources/grap/a.txt","content_sha256":"a","ingested_at":"now",
      "metadata":{"collection":"grap","title":"Law","jurisdiction":"India","legal_status":"verified",
      "authority":"X","source_url":"","version_label":"1","effective_from":None,"effective_to":None,
      "document_type":"act","language":"en"},"chunks":[{"section":"s","text":"dust emissions"}]}
    upsert_document({**base,"version_id":"v1"},db)
    upsert_document({**base,"version_id":"v2","content_sha256":"b"},db)
    with connect(db) as conn:
      rows=conn.execute("select version_id,active from documents order by version_id").fetchall()
    assert [(r["version_id"],r["active"]) for r in rows]==[("v1",0),("v2",1)]
