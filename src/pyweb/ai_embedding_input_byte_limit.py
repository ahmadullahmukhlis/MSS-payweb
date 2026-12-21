from math import isfinite
class BoundedEmbeddingProvider:
    def __init__(self,provider,*,max_bytes=16384,dimension=None):
        if type(max_bytes) is not int or not 1<=max_bytes<=1048576 or (dimension is not None and (type(dimension) is not int or not 1<=dimension<=8192)):raise ValueError("Invalid embedding policy")
        if not callable(getattr(provider,"embed",None)):raise TypeError("Embedding provider required")
        self.provider,self.max_bytes,self.dimension=provider,max_bytes,dimension
    def embed(self,text):
        if not isinstance(text,str) or not text.strip() or len(text)>self.max_bytes:raise ValueError("Invalid embedding input")
        try:raw=text.encode("utf-8")
        except UnicodeError:raise ValueError("Invalid embedding input") from None
        if len(raw)>self.max_bytes:raise ValueError("Invalid embedding input")
        result=self.provider.embed(text)
        if self.dimension is not None:
            if not isinstance(result,(tuple,list)) or len(result)!=self.dimension or any(type(v) not in (int,float) or not isfinite(v) for v in result):raise ValueError("Invalid embedding vector")
            return list(result)
        return result
    def complete(self,messages):return self.provider.complete(messages)

def validate_byte_budget(max_bytes):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid input budget")
    return max_bytes

def input_bytes(text):
    if not isinstance(text,str) or not text.strip():raise ValueError("Empty embedding input")
    return len(text.encode("utf-8"))

def require_input(text,*,max_bytes=16384):
    if input_bytes(text)>validate_byte_budget(max_bytes):raise ValueError("Input exceeds budget")
    return text

def remaining_budget(text,*,max_bytes=16384):
    return validate_byte_budget(max_bytes)-input_bytes(require_input(text,max_bytes=max_bytes))

def split_input(text,*,max_bytes=16384,max_chunks=100):
    input_bytes(text);validate_byte_budget(max_bytes)
    if type(max_chunks) is not int or not 1<=max_chunks<=1000:raise ValueError("Invalid chunk limit")
    parts=[];buf=[];size=0
    for char in text:
        n=len(char.encode("utf-8"))
        if n>max_bytes:raise ValueError("Character exceeds budget")
        if size+n>max_bytes:
            parts.append("".join(buf));buf=[];size=0
            if len(parts)>=max_chunks:raise ValueError("Chunk limit exceeded")
        buf.append(char);size+=n
    if buf:parts.append("".join(buf))
    return tuple(parts)

def prepare_batch(texts,*,max_bytes=16384,max_total=1048576,max_items=100):
    from itertools import islice
    validate_byte_budget(max_bytes)
    if isinstance(texts,str) or type(max_total) is not int or not 1<=max_total<=16777216 or type(max_items) is not int or not 1<=max_items<=1000:raise ValueError("Invalid batch settings")
    rows=[];total=0
    for text in islice(texts,max_items+1):
        if len(rows)>=max_items:raise ValueError("Batch item limit")
        require_input(text,max_bytes=max_bytes);total+=input_bytes(text)
        if total>max_total:raise ValueError("Batch exceeds budget")
        rows.append(text)
    return tuple(rows)

def batch_report(texts,**limits):
    rows=prepare_batch(texts,**limits);sizes=tuple(map(input_bytes,rows))
    return {"count":len(rows),"bytes":sum(sizes),"largest":max(sizes,default=0)}

def embed_checked(provider,text,*,max_bytes=16384):
    return provider.embed(require_input(text,max_bytes=max_bytes))

def embed_batch(provider,texts,**limits):
    return tuple(provider.embed(text) for text in prepare_batch(texts,**limits))

def embed_authorized(provider,texts,*,actor,authorize,**limits):
    rows=prepare_batch(texts,**limits)
    if actor is None or not callable(authorize) or any(authorize(actor,text) is not True for text in rows):raise PermissionError("Embedding denied")
    return tuple(provider.embed(text) for text in rows)


def embedding_vector(value,*,dimension):
    if type(dimension) is not int or not 1<=dimension<=8192 or not isinstance(value,(tuple,list)) or len(value)!=dimension or any(type(v) not in (int,float) or not isfinite(v) for v in value):raise ValueError('Invalid embedding vector')
    return tuple(value)


def embedding_vectors(values,*,dimension,max_items=100):
    from itertools import islice
    if type(max_items) is not int or not 1<=max_items<=1000:raise ValueError('Invalid item budget')
    rows=tuple(islice(values,max_items+1))
    if len(rows)>max_items:raise ValueError('Too many embeddings')
    return tuple(embedding_vector(v,dimension=dimension) for v in rows)


def embed_validated(provider,text,*,dimension,max_bytes=16384):
    return embedding_vector(embed_checked(provider,text,max_bytes=max_bytes),dimension=dimension)


def embed_validated_batch(provider,texts,*,dimension,**limits):
    rows=prepare_batch(texts,**limits)
    if type(dimension) is not int or not 1<=dimension<=8192:raise ValueError('Invalid dimension')
    return tuple(embedding_vector(provider.embed(text),dimension=dimension) for text in rows)


def deduplicate_inputs(texts,**limits):
    rows=prepare_batch(texts,**limits);unique=tuple(dict.fromkeys(rows));index={v:i for i,v in enumerate(unique)}
    return unique,tuple(index[v] for v in rows)


def embed_deduplicated(provider,texts,*,dimension,**limits):
    unique,indices=deduplicate_inputs(texts,**limits);vectors=embed_validated_batch(provider,unique,dimension=dimension,**limits)
    return tuple(vectors[i] for i in indices)


def input_digest(text,*,max_bytes=16384):
    from hashlib import sha256
    return sha256(require_input(text,max_bytes=max_bytes).encode('utf-8')).hexdigest()


def input_batch_digests(texts,**limits):
    rows=prepare_batch(texts,**limits)
    return tuple(input_digest(v,max_bytes=limits.get('max_bytes',16384)) for v in rows)


def embedding_input_plan(texts,**limits):
    rows=prepare_batch(texts,**limits);unique,indices=deduplicate_inputs(rows,**limits)
    return {'items':len(rows),'unique_items':len(unique),'bytes':sum(map(input_bytes,rows)),'unique_bytes':sum(map(input_bytes,unique))}


def embed_authorized_validated(provider,texts,*,actor,authorize,dimension,**limits):
    rows=prepare_batch(texts,**limits)
    if actor is None or not callable(authorize) or any(authorize(actor,t) is not True for t in rows):raise PermissionError('Embedding denied')
    return embed_validated_batch(provider,rows,dimension=dimension,**limits)

def input_batch_sizes(texts,**limits):
    return tuple(map(input_bytes,prepare_batch(texts,**limits)))

def input_batch_remaining(texts,*,max_total=1048576,**limits):
    return max_total-sum(input_batch_sizes(texts,max_total=max_total,**limits))

def input_duplicate_indices(texts,**limits):
    seen=set();result=[]
    for i,v in enumerate(prepare_batch(texts,**limits)):
        if v in seen: result.append(i)
        seen.add(v)
    return tuple(result)

def input_require_distinct(texts,**limits):
    rows=prepare_batch(texts,**limits)
    if len(rows)!=len(set(rows)): raise ValueError('Duplicate inputs')
    return rows

def input_batch_groups(texts,**limits):
    result={}
    for i,v in enumerate(prepare_batch(texts,**limits)): result.setdefault(v,[]).append(i)
    return tuple(tuple(v) for v in result.values())

def input_batch_partition(texts,*,batch_bytes,max_items=100,**limits):
    validate_byte_budget(batch_bytes);rows=prepare_batch(texts,max_items=max_items,**limits);result=[];current=[];size=0
    for row in rows:
        n=input_bytes(row)
        if n>batch_bytes: raise ValueError('Item exceeds batch size')
        if size+n>batch_bytes: result.append(tuple(current));current=[];size=0
        current.append(row);size+=n
    if current: result.append(tuple(current))
    return tuple(result)

def input_batch_digest(texts,**limits):
    import hashlib,json
    return hashlib.sha256(json.dumps(input_batch_digests(texts,**limits),separators=(',',':')).encode()).hexdigest()

def input_require_digest(texts,expected,**limits):
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected): raise ValueError('Invalid digest')
    actual=input_batch_digest(texts,**limits)
    if not hmac.compare_digest(actual,expected): raise ValueError('Digest mismatch')
    return actual

def embedding_batch_dimension_report(vectors,*,dimension,max_items=100):
    rows=embedding_vectors(vectors,dimension=dimension,max_items=max_items)
    return {'count':len(rows),'dimension':dimension,'zero_vectors':tuple(i for i,v in enumerate(rows) if not any(v))}

def embed_partitioned(provider,texts,*,dimension,batch_bytes,**limits):
    groups=input_batch_partition(texts,batch_bytes=batch_bytes,**limits)
    if type(dimension) is not int or not 1<=dimension<=8192: raise ValueError('Invalid dimension')
    return tuple(embedding_vector(provider.embed(v),dimension=dimension) for group in groups for v in group)
