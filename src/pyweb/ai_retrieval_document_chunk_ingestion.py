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
