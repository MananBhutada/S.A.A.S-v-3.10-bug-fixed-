"""SQLite metadata/vector index with optional SentenceTransformers backends."""
from __future__ import annotations
import hashlib,json,math,os,sqlite3
from pathlib import Path
from typing import Any

DEFAULT_EMBED_MODEL=os.getenv("SAAS_POLICY_EMBED_MODEL","sentence-transformers/all-MiniLM-L6-v2")
DEFAULT_RERANK_MODEL=os.getenv("SAAS_POLICY_RERANK_MODEL","cross-encoder/ms-marco-MiniLM-L-6-v2")

def connect(path:Path):
    path.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(str(path),timeout=30)
    db.row_factory=sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS documents(
      version_id TEXT PRIMARY KEY, collection TEXT NOT NULL, title TEXT NOT NULL,
      jurisdiction TEXT, legal_status TEXT, authority TEXT, source_url TEXT,
      source_path TEXT NOT NULL, content_sha256 TEXT NOT NULL, version_label TEXT,
      effective_from TEXT, effective_to TEXT, document_type TEXT, language TEXT,
      ingested_at TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);
    CREATE INDEX IF NOT EXISTS ix_policy_docs_collection ON documents(collection,active);
    CREATE TABLE IF NOT EXISTS policy_chunks(
      chunk_id TEXT PRIMARY KEY, version_id TEXT NOT NULL, collection TEXT NOT NULL,
      chunk_index INTEGER NOT NULL, section TEXT, text TEXT NOT NULL,
      embedding_json TEXT, embedding_model TEXT, FOREIGN KEY(version_id) REFERENCES documents(version_id));
    CREATE INDEX IF NOT EXISTS ix_policy_chunks_collection ON policy_chunks(collection);
    """)
    return db

_EMBEDDERS={}
_RERANKERS={}
def _embedder(model_name:str=DEFAULT_EMBED_MODEL):
    if model_name in _EMBEDDERS: return _EMBEDDERS[model_name]
    try: from sentence_transformers import SentenceTransformer
    except ImportError: return None
    try: model=SentenceTransformer(model_name)
    except Exception: return None
    _EMBEDDERS[model_name]=model
    return model

def _reranker(model_name:str=DEFAULT_RERANK_MODEL):
    if model_name in _RERANKERS: return _RERANKERS[model_name]
    from sentence_transformers import CrossEncoder
    model=CrossEncoder(model_name)
    _RERANKERS[model_name]=model
    return model

def _vector(texts:list[str],model_name:str=DEFAULT_EMBED_MODEL):
    model=_embedder(model_name)
    if model is None: return None
    vectors=model.encode_document(texts,normalize_embeddings=True,show_progress_bar=False)
    return [v.tolist() for v in vectors]

def upsert_document(record:dict[str,Any],db_path:Path):
    meta=record["metadata"]; chunks=record["chunks"]
    vectors=_vector([c["text"] for c in chunks])
    with connect(db_path) as db:
        # A changed source is a new immutable version; only one version per source path is active.
        db.execute("UPDATE documents SET active=0 WHERE source_path=?",(record["source_path"],))
        db.execute("""INSERT OR REPLACE INTO documents
          (version_id,collection,title,jurisdiction,legal_status,authority,source_url,source_path,
           content_sha256,version_label,effective_from,effective_to,document_type,language,ingested_at,active)
          VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)""",
          (record["version_id"],meta["collection"],meta["title"],meta["jurisdiction"],meta["legal_status"],
           meta["authority"],meta["source_url"],record["source_path"],record["content_sha256"],
           meta["version_label"],meta["effective_from"],meta["effective_to"],meta["document_type"],
           meta["language"],record["ingested_at"]))
        db.execute("DELETE FROM policy_chunks WHERE version_id=?",(record["version_id"],))
        for i,ch in enumerate(chunks):
            chunk_id=hashlib.sha256((record["version_id"]+":"+str(i)).encode()).hexdigest()
            db.execute("""INSERT OR REPLACE INTO policy_chunks
              (chunk_id,version_id,collection,chunk_index,section,text,embedding_json,embedding_model)
              VALUES (?,?,?,?,?,?,?,?)""",
              (chunk_id,record["version_id"],meta["collection"],i,ch["section"],ch["text"],
               json.dumps(vectors[i]) if vectors else None,DEFAULT_EMBED_MODEL if vectors else None))
        # If model became available after initial lexical ingestion, explicit reindex fills nulls.
        db.commit()

def _cosine(a:list[float],b:list[float])->float:
    if len(a)!=len(b): return 0.0
    dot=sum(x*y for x,y in zip(a,b))
    na=math.sqrt(sum(x*x for x in a)); nb=math.sqrt(sum(y*y for y in b))
    return dot/(na*nb) if na and nb else 0.0

def _terms(value:str)->list[str]:
    import re
    return [t for t in re.findall(r"[a-z0-9]+",value.lower()) if len(t)>1]

def _bm25(query:str,text:str,avg_len:float=120.0)->float:
    # Single-query BM25-like local score; collection IDF is applied in search_chunks below.
    q=_terms(query); d=_terms(text)
    if not q or not d:return 0.0
    from collections import Counter
    counts=Counter(d); score=0.0; k1=1.2; b=0.75
    for term in set(q):
        tf=counts.get(term,0)
        if tf: score += (tf*(k1+1))/(tf+k1*(1-b+b*len(d)/max(avg_len,1)))
    return score

def search_chunks(query:str,collection:str,db_path:Path,top_k:int=8,candidate_k:int=40,
                  use_reranker:bool=True)->dict[str,Any]:
    with connect(db_path) as db:
        rows=db.execute("""SELECT c.*,d.title,d.jurisdiction,d.legal_status,d.authority,d.source_url,
          d.source_path,d.version_label,d.effective_from,d.effective_to,d.content_sha256,d.ingested_at,
          d.document_type,d.language FROM policy_chunks c JOIN documents d USING(version_id)
          WHERE c.collection=? AND d.active=1""",(collection,)).fetchall()
    if not rows: return {"results":[],"retrieval_mode":"empty_index","reranker":"not_run"}
    model=None; query_vec=None
    if any(row["embedding_json"] for row in rows):
        model=_embedder()
        if model is not None:
            try: query_vec=model.encode_query([query],normalize_embeddings=True,show_progress_bar=False)[0].tolist()
            except Exception: query_vec=None
    avg_len=sum(len(_terms(row["text"])) for row in rows)/max(1,len(rows))
    terms=set(_terms(query))
    df={term:sum(1 for row in rows if term in set(_terms(row["text"]))) for term in terms}
    ranked=[]
    for row in rows:
        raw=_bm25(query,row["text"],avg_len)
        # Smooth IDF, then bounded normalization keeps lexical and cosine scores comparable.
        lexical=sum((math.log(1+(len(rows)-df[t]+0.5)/(df[t]+0.5)) if df[t] else 0.0)
                    for t in terms if t in set(_terms(row["text"]))) * min(1.0,raw/4.0)
        dense=0.0
        if query_vec and row["embedding_json"]:
            dense=_cosine(query_vec,json.loads(row["embedding_json"]))
        score=(0.35*lexical+0.65*dense) if query_vec and row["embedding_json"] else lexical
        if score>0: ranked.append((score,lexical,dense,row))
    ranked.sort(key=lambda x:(-x[0],x[3]["chunk_id"]))
    candidates=ranked[:max(top_k,candidate_k)]
    reranker_used=False
    if use_reranker and candidates:
        try:
            reranker=_reranker()
            pairs=[(query,item[3]["text"]) for item in candidates]
            scores=reranker.predict(pairs).tolist()
            candidates=sorted(zip(scores,candidates),key=lambda x:-float(x[0]))
            ranked_out=[(float(s),item[1],item[2],item[3]) for s,item in candidates[:top_k]]
            reranker_used=True
        except Exception:
            ranked_out=candidates[:top_k]
    else: ranked_out=candidates[:top_k]
    results=[]
    for score,lexical,dense,row in ranked_out:
        results.append({"chunk_id":row["chunk_id"],"document_id":row["version_id"],
          "title":row["title"],"section":row["section"],"text":row["text"],
          "collection":row["collection"],"jurisdiction":row["jurisdiction"],
          "legal_status":row["legal_status"],"authority":row["authority"],
          "source_url":row["source_url"],"source_path":row["source_path"],
          "version_label":row["version_label"],"effective_from":row["effective_from"],
          "effective_to":row["effective_to"],"content_sha256":row["content_sha256"],
          "ingested_at":row["ingested_at"],"document_type":row["document_type"],
          "language":row["language"],"score":round(float(score),6),
          "lexical_score":round(float(lexical),6),"dense_score":round(float(dense),6)})
    return {"results":results,"retrieval_mode":"dense_hybrid" if query_vec else "lexical_fallback",
            "reranker":"cross_encoder" if reranker_used else "not_available_or_disabled",
            "candidate_count":len(candidates),"indexed_chunks":len(rows)}

def reindex_embeddings(db_path:Path,model_name:str=DEFAULT_EMBED_MODEL)->dict[str,int]:
    model=_embedder(model_name)
    if model is None: raise RuntimeError("Install policy-rag extra: pip install -r policy/requirements-rag.txt")
    with connect(db_path) as db:
        rows=db.execute("SELECT chunk_id,text FROM policy_chunks WHERE embedding_json IS NULL OR embedding_model<>?",(model_name,)).fetchall()
        if not rows:return {"embedded":0}
        vectors=model.encode_document([r["text"] for r in rows],normalize_embeddings=True,show_progress_bar=True)
        for row,vector in zip(rows,vectors):
            db.execute("UPDATE policy_chunks SET embedding_json=?,embedding_model=? WHERE chunk_id=?",
                       (json.dumps(vector.tolist()),model_name,row["chunk_id"]))
        db.commit()
    return {"embedded":len(rows)}
