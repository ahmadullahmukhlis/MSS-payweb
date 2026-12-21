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


def prepare_records(records,*,max_records=1000,max_text_chars=100000):
    from itertools import islice
    if type(max_records) is not int or not 1<=max_records<=10000 or type(max_text_chars) is not int or not 1<=max_text_chars<=100000: raise ValueError('Invalid bounds')
    items=[];seen=set()
    for key,text in islice(records,max_records+1):
        if len(items)>=max_records or not isinstance(key,str) or not key or key in seen or not isinstance(text,str) or not text.strip() or len(text)>max_text_chars: raise ValueError('Invalid record')
        seen.add(key);items.append((key,text))
    return tuple(items)


def record_batches(records,*,batch_size=16,max_records=1000):
    if type(batch_size) is not int or not 1<=batch_size<=128: raise ValueError('Invalid batch size')
    items=prepare_records(records,max_records=max_records)
    return tuple(items[i:i+batch_size] for i in range(0,len(items),batch_size))


def validate_vector(vector,*,dimension=None,max_dimension=8192):
    from itertools import islice
    if type(max_dimension) is not int or not 1<=max_dimension<=8192 or dimension is not None and (type(dimension) is not int or not 1<=dimension<=max_dimension): raise ValueError('Invalid dimension')
    values=tuple(islice(vector,max_dimension+1))
    if not 1<=len(values)<=max_dimension or dimension is not None and len(values)!=dimension or any(type(v) not in (int,float) or not math.isfinite(v) for v in values): raise ValueError('Invalid vector')
    return values


def validate_batch(vectors,count,*,dimension=None):
    from itertools import islice
    if type(count) is not int or not 0<=count<=128: raise ValueError('Invalid batch count')
    rows=tuple(islice(vectors,count+1))
    if len(rows)!=count: raise ValueError('Embedding count mismatch')
    result=[]
    for row in rows:
        v=validate_vector(row,dimension=dimension)
        dimension=len(v);result.append(v)
    return tuple(result)


def prepare_embeddings(embed_batch,records,*,batch_size=16,max_records=1000,max_elements=1000000):
    if type(max_elements) is not int or not 1<=max_elements<=10000000: raise ValueError('Invalid element budget')
    result=[];dimension=None;elements=0
    for group in record_batches(records,batch_size=batch_size,max_records=max_records):
        vectors=validate_batch(embed_batch([text for _,text in group]),len(group),dimension=dimension)
        dimension=len(vectors[0]);elements+=dimension*len(vectors)
        if elements>max_elements: raise ValueError('Embedding element budget exceeded')
        result.extend((key,vector,text) for (key,text),vector in zip(group,vectors,strict=True))
    return tuple(result)


def ingest_validated(index,embed_batch,records,**bounds):
    rows=prepare_embeddings(embed_batch,records,**bounds)
    for key,vector,text in rows: index.put(key,list(vector),text)
    return len(rows)


def embedding_dimension(vector):
    return len(validate_vector(vector))


def embedding_norm(vector):
    return math.hypot(*validate_vector(vector))


def normalize_embedding(vector):
    values=validate_vector(vector);norm=math.hypot(*values)
    if not math.isfinite(norm) or norm==0: raise ValueError('Invalid norm')
    return tuple(v/norm for v in values)


def embedding_plan(records,*,batch_size=16,max_records=1000):
    groups=record_batches(records,batch_size=batch_size,max_records=max_records)
    return {'records':sum(map(len,groups)),'batches':len(groups),'characters':sum(len(text) for group in groups for _,text in group)}

