import json
from .agents import VectorRecord
def import_vectors(index,records,*,max_records=100,max_bytes=1048576):
    if any(type(v) is not int or v<1 for v in (max_records,max_bytes)):raise ValueError("Invalid import budget")
    prepared=[]
    seen=set()
    total=0
    for key,vector,text in records:
        if len(prepared)>=max_records or not isinstance(key,str) or not 1<=len(key)<=180 or key in seen or not isinstance(text,str) or len(text)>100000:raise ValueError("Invalid record")
        encoded=json.dumps(index.normalize(vector),allow_nan=False)
        total+=len(key.encode())+len(text.encode())+len(encoded.encode())
        if total>max_bytes:raise ValueError("Import exceeds byte budget")
        seen.add(key)
        prepared.append((key,encoded,text))
    with index.db.transaction() as s:
        for key,vector,text in prepared:s.merge(VectorRecord(collection=index.collection,key=key,vector=vector,text=text))
    return len(prepared)
