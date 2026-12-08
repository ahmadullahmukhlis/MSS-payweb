import math

def ingest(index,embed_batch,records,*,batch_size=16,max_records=1000):
    if type(batch_size) is not int or not 1<=batch_size<=128 or type(max_records) is not int or not 1<=max_records<=10000:
        raise ValueError("Invalid ingestion bounds")
    items=[]
    keys=set()
    for key,text in records:
        if not isinstance(key,str) or not key or key in keys or not isinstance(text,str) or not text.strip() or len(text)>100000:
            raise ValueError("Invalid or duplicate record")
        keys.add(key)
        items.append((key,text))
        if len(items)>max_records: raise ValueError("Too many records")
    count=0
    for start in range(0,len(items),batch_size):
        group=items[start:start+batch_size]
        vectors=list(embed_batch([text for _,text in group]))
        if len(vectors)!=len(group): raise ValueError("Embedding count mismatch")
        for vector in vectors:
            if not vector or not all(isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v) for v in vector): raise ValueError("Invalid vector")
        for (key,text),vector in zip(group,vectors,strict=True):
            index.put(key,vector,text)
            count+=1
    return count
