import hashlib,json
from .agents import VectorRecord
def ingest_document(index,provider,document_id,text,*,chunk_chars=2000,overlap=200,max_chunks=100):
    if not isinstance(document_id,str) or not document_id or len(document_id)>128 or not isinstance(text,str) or not text.strip():raise ValueError("Invalid document")
    if any(type(v) is not int for v in (chunk_chars,overlap,max_chunks)) or not 1<=chunk_chars<=10000 or not 0<=overlap<chunk_chars or not 1<=max_chunks<=1000:raise ValueError("Invalid chunk settings")
    step=chunk_chars-overlap
    parts=[]
    for start in range(0,len(text),step):
        if len(parts)>=max_chunks:raise ValueError("Chunk limit exceeded")
        parts.append(text[start:start+chunk_chars])
        if start+chunk_chars>=len(text):break
    prefix=hashlib.sha256(document_id.encode()).hexdigest()+":"
    prepared=[(prefix+str(i),json.dumps(index.normalize(provider.embed(part)),allow_nan=False),part) for i,part in enumerate(parts)]
    from sqlalchemy import delete
    with index.db.transaction() as s:
        s.execute(delete(VectorRecord).where(VectorRecord.collection==index.collection,VectorRecord.key.startswith(prefix)))
        for key,vector,part in prepared:s.add(VectorRecord(collection=index.collection,key=key,vector=vector,text=part))
    return len(prepared)

def validate_document(document_id,text,*,max_bytes=1048576):
    if not isinstance(document_id,str) or not 1<=len(document_id)<=128 or any(ord(c)<32 for c in document_id) or not isinstance(text,str) or not text.strip() or type(max_bytes) is not int or not 1<=max_bytes<=16777216 or len(text.encode())>max_bytes:raise ValueError("Invalid document")
    return document_id,text

def validate_chunk_settings(chunk_chars,overlap,max_chunks):
    if any(type(v) is not int for v in (chunk_chars,overlap,max_chunks)) or not 1<=chunk_chars<=10000 or not 0<=overlap<chunk_chars or not 1<=max_chunks<=1000:raise ValueError("Invalid chunk settings")
    return chunk_chars,overlap,max_chunks

def chunk_spans(text,*,chunk_chars=2000,overlap=200,max_chunks=100):
    validate_document("planning",text);validate_chunk_settings(chunk_chars,overlap,max_chunks)
    spans=[]
    for start in range(0,len(text),chunk_chars-overlap):
        if len(spans)>=max_chunks:raise ValueError("Chunk limit exceeded")
        end=min(len(text),start+chunk_chars);spans.append((start,end))
        if end==len(text):break
    return tuple(spans)

def document_prefix(document_id):
    validate_document(document_id,"validation")
    return hashlib.sha256(document_id.encode()).hexdigest()+":"

def chunk_plan(document_id,text,**settings):
    validate_document(document_id,text);prefix=document_prefix(document_id)
    return tuple({"id":prefix+str(i),"start":a,"end":b,"bytes":len(text[a:b].encode())} for i,(a,b) in enumerate(chunk_spans(text,**settings)))

def document_report(document_id,text,**settings):
    rows=chunk_plan(document_id,text,**settings)
    return {"chunks":len(rows),"document_bytes":len(text.encode()),"embedding_bytes":sum(r["bytes"] for r in rows)}

def require_embedding_budget(document_id,text,*,max_total_bytes=2097152,**settings):
    if type(max_total_bytes) is not int or not 1<=max_total_bytes<=16777216:raise ValueError("Invalid embedding budget")
    report=document_report(document_id,text,**settings)
    if report["embedding_bytes"]>max_total_bytes:raise ValueError("Embedding budget exceeded")
    return report

def ingest_checked(index,provider,document_id,text,*,max_total_bytes=2097152,**settings):
    require_embedding_budget(document_id,text,max_total_bytes=max_total_bytes,**settings)
    return ingest_document(index,provider,document_id,text,**settings)

def ingest_authorized(index,provider,document_id,text,*,actor,authorize,**settings):
    validate_document(document_id,text)
    if actor is None or not callable(authorize) or authorize(actor,index.collection,document_id) is not True:raise PermissionError("Ingestion denied")
    return ingest_checked(index,provider,document_id,text,**settings)

def ingest_report(index,provider,document_id,text,*,actor,authorize,max_total_bytes=2097152,**settings):
    planned=require_embedding_budget(document_id,text,max_total_bytes=max_total_bytes,**settings)
    count=ingest_authorized(index,provider,document_id,text,actor=actor,authorize=authorize,max_total_bytes=max_total_bytes,**settings)
    return {**planned,"stored":count}
