"""Versioned, section-aware policy document ingestion and chunking.

Optional PDF support: install pypdf. No network fetches are performed: source
documents must be placed in policy/sources/<collection>/ with a metadata sidecar.
"""
from __future__ import annotations
import argparse, hashlib, json, re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parent.parent
SOURCE_ROOT=ROOT/"policy"/"sources"
INDEX_PATH=ROOT/"data"/"policy_rag_index.sqlite3"
SUPPORTED={".txt",".md",".html",".htm",".pdf",".json"}

class _HTMLText(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in {"script","style","noscript"}: self.skip+=1
        elif tag in {"p","br","div","li","h1","h2","h3","tr"}: self.parts.append("\n")
    def handle_endtag(self,tag):
        if tag in {"script","style","noscript"} and self.skip: self.skip-=1
        elif tag in {"p","div","li","h1","h2","h3","tr"}: self.parts.append("\n")
    def handle_data(self,data):
        if not self.skip: self.parts.append(data)
    def text(self): return "\n".join(x.strip() for x in self.parts if x.strip())

def extract_text(path:Path)->str:
    suffix=path.suffix.lower()
    if suffix==".pdf":
        try: from pypdf import PdfReader
        except ImportError as exc: raise RuntimeError("PDF ingestion requires: pip install pypdf") from exc
        reader=PdfReader(str(path))
        pages=[]
        for n,page in enumerate(reader.pages,1):
            pages.append(f"\n[PAGE {n}]\n"+(page.extract_text() or ""))
        return "\n".join(pages)
    raw=path.read_text(encoding="utf-8",errors="replace")
    if suffix in {".html",".htm"}:
        parser=_HTMLText(); parser.feed(raw); return parser.text()
    if suffix==".json":
        obj=json.loads(raw)
        return json.dumps(obj,ensure_ascii=False,indent=2)
    return raw

def _split_sections(text:str)->list[tuple[str,str]]:
    """Keep Markdown/numbered headings as section boundaries."""
    sections=[]; heading="Document"
    buf=[]
    pattern=re.compile(r"^\s*(#{1,6}\s+.+|(?:SECTION|CHAPTER|PART)\s+[A-Z0-9IVX.-]+.*|\d+(?:\.\d+)*\s+[A-Z][^.!?]{2,100})\s*$",re.I)
    for line in text.splitlines():
        if pattern.match(line) and buf:
            body="\n".join(buf).strip()
            if body: sections.append((heading,body))
            heading=line.strip().lstrip("#").strip(); buf=[]
        elif pattern.match(line):
            heading=line.strip().lstrip("#").strip()
        else: buf.append(line)
    body="\n".join(buf).strip()
    if body: sections.append((heading,body))
    return sections or [("Document",text.strip())]

def chunk_document(text:str,*,max_chars:int=1500,overlap_chars:int=220)->list[dict[str,Any]]:
    """Chunk by section then paragraph/sentence; overlap never crosses headings."""
    if max_chars<300 or overlap_chars<0 or overlap_chars>=max_chars:
        raise ValueError("Require max_chars >= 300 and 0 <= overlap_chars < max_chars")
    chunks=[]
    for heading,section in _split_sections(text):
        paras=[re.sub(r"\s+"," ",p).strip() for p in re.split(r"\n\s*\n",section) if p.strip()]
        units=[]
        for para in paras:
            if len(para)<=max_chars: units.append(para); continue
            sentences=re.split(r"(?<=[.!?;:])\s+",para)
            current=""
            for sentence in sentences:
                if len(sentence)>max_chars:
                    if current: units.append(current); current=""
                    for i in range(0,len(sentence),max_chars):
                        units.append(sentence[i:i+max_chars])
                elif len(current)+len(sentence)+1<=max_chars:
                    current=(current+" "+sentence).strip()
                else:
                    if current: units.append(current)
                    current=sentence
            if current: units.append(current)
        current=""
        for unit in units:
            if len(current)+len(unit)+2<=max_chars:
                current=(current+"\n\n"+unit).strip()
            else:
                if current: chunks.append((heading,current))
                prefix=current[-overlap_chars:] if overlap_chars and current else ""
                current=(prefix+"\n"+unit).strip() if prefix else unit
                if len(current)>max_chars:
                    current=current[-max_chars:]
        if current: chunks.append((heading,current))
    return [{"chunk_index":i,"section":h,"text":body} for i,(h,body) in enumerate(chunks)]

def _metadata(path:Path)->dict[str,Any]:
    sidecar=path.with_suffix(path.suffix+".meta.json")
    if sidecar.exists(): meta=json.loads(sidecar.read_text(encoding="utf-8"))
    else: meta={}
    collection=path.parent.name
    if collection not in {"grap","pgrap","international"}:
        raise ValueError(f"Place source under policy/sources/{{grap|pgrap|international}}/: {path}")
    meta.setdefault("collection",collection)
    meta.setdefault("title",path.stem.replace("_"," ").title())
    meta.setdefault("jurisdiction","UNSPECIFIED — verify before use")
    meta.setdefault("legal_status","unverified")
    meta.setdefault("source_url","")
    meta.setdefault("document_type","reference")
    meta.setdefault("language","en")
    meta.setdefault("effective_from",None)
    meta.setdefault("effective_to",None)
    meta.setdefault("authority","")
    meta.setdefault("version_label","")
    return meta

def ingest_file(path:Path,db_path:Path=INDEX_PATH,max_chars:int=1500,overlap_chars:int=220)->dict[str,Any]:
    from services.policy_vector_index import upsert_document
    path=path.resolve()
    if path.suffix.lower() not in SUPPORTED: raise ValueError(f"Unsupported file type: {path.suffix}")
    text=extract_text(path)
    if not text.strip(): raise ValueError(f"No extractable text in {path.name}")
    meta=_metadata(path)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    chunks=chunk_document(text,max_chars=max_chars,overlap_chars=overlap_chars)
    version_id=hashlib.sha256((meta["collection"]+"|"+str(path)+"|"+digest).encode()).hexdigest()
    record={"version_id":version_id,"content_sha256":digest,"source_path":str(path.relative_to(ROOT)),
            "ingested_at":datetime.now(timezone.utc).isoformat(),"metadata":meta,"chunks":chunks}
    upsert_document(record,db_path)
    return {"source":record["source_path"],"version_id":version_id,"sha256":digest,
            "chunks":len(chunks),"characters":len(text),"collection":meta["collection"],
            "legal_status":meta["legal_status"]}

def ingest_directory(source_root:Path=SOURCE_ROOT,db_path:Path=INDEX_PATH)->dict[str,Any]:
    outcomes=[]
    if not source_root.exists(): return {"ingested":0,"skipped":0,"results":[],"message":"Create policy/sources/<collection>/ and add source files."}
    for path in sorted(source_root.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED:
            outcomes.append(ingest_file(path,db_path))
    return {"ingested":len(outcomes),"results":outcomes,"index":str(db_path)}

def main():
    parser=argparse.ArgumentParser(description="Ingest versioned policy sources into the S.A.A.S. RAG index")
    parser.add_argument("--source-dir",type=Path,default=SOURCE_ROOT)
    parser.add_argument("--index",type=Path,default=INDEX_PATH)
    args=parser.parse_args()
    print(json.dumps(ingest_directory(args.source_dir,args.index),indent=2))
if __name__=="__main__": main()
