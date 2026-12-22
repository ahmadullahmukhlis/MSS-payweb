"""Select ranked authorized hits with deterministic per-document quotas."""
from itertools import islice
from math import isfinite
def _valid_identity(value):
    return isinstance(value,str) and 1<=len(value)<=256 and bool(value.strip()) and value.isprintable()

def diverse_hits(hits,*,limit=5,per_document=1,threshold=-1,maximum=1000):
    if any(type(v) is not int for v in (limit,per_document,maximum)) or not 1<=per_document<=limit<=100 or not limit<=maximum<=10000 or type(threshold) not in (int,float) or not isfinite(threshold) or not -1<=threshold<=1:
        raise ValueError("Invalid retrieval policy")
    rows=list(islice(hits,maximum+1))
    if len(rows)>maximum: raise ValueError("Retrieval inventory exceeded")
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or not _valid_identity(row.get("id")) or row["id"] in seen or not _valid_identity(row.get("document")) or type(row.get("score")) not in (int,float) or not isfinite(row["score"]) or not -1<=row["score"]<=1:
            raise ValueError("Invalid retrieval hit")
        seen.add(row["id"])
    result=[];counts={}
    for row in sorted(rows,key=lambda r:(-r["score"],r["id"])):
        if row["score"]<threshold: continue
        doc=row["document"]
        if counts.get(doc,0)>=per_document: continue
        result.append(dict(row));counts[doc]=counts.get(doc,0)+1
        if len(result)==limit: break
    return result


def document_counts(hits,*,maximum=1000):
    from collections import Counter
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(hits,maximum+1))
    if len(rows)>maximum or any(not isinstance(r,dict) or not _valid_identity(r.get('document')) for r in rows): raise ValueError('Invalid retrieval inventory')
    return dict(Counter(r['document'] for r in rows))


def document_coverage(hits,**limits):
    return len(document_counts(hits,**limits))


def diversity_ratio(hits,**limits):
    counts=document_counts(hits,**limits);total=sum(counts.values())
    return len(counts)/total if total else None


def document_best_hits(hits,*,maximum=1000,threshold=-1):
    return tuple(diverse_hits(hits,limit=100,per_document=1,threshold=threshold,maximum=max(100,maximum)))


def diverse_authorized(hits,*,actor,authorize,limit=5,per_document=1,threshold=-1,maximum=1000):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or type(maximum) is not int or not 1<=maximum<=10000: raise PermissionError('Retrieval denied')
    rows=tuple(islice(hits,maximum+1))
    if len(rows)>maximum: raise ValueError('Retrieval budget exceeded')
    if any(not isinstance(r,dict) or not _valid_identity(r.get('document')) or not _valid_identity(r.get('id')) for r in rows): raise ValueError('Invalid hit')
    return diverse_hits([r for r in rows if sync_call(authorize,actor,r['document'],r['id']) is True],limit=limit,per_document=per_document,threshold=threshold,maximum=maximum)


def diverse_report(hits,**options):
    rows=tuple(islice(hits,options.get('maximum',1000)+1));selected=diverse_hits(rows,**options)
    return {'input_count':len(rows),'selected_count':len(selected),'documents':document_counts(selected),'selected':selected}


def require_document_coverage(hits,minimum,**options):
    if type(minimum) is not int or not 1<=minimum<=100: raise ValueError('Invalid coverage')
    selected=diverse_hits(hits,**options)
    if document_coverage(selected)<minimum: raise LookupError('Insufficient document coverage')
    return selected


def document_quota_remaining(hits,per_document):
    if type(per_document) is not int or not 1<=per_document<=100: raise ValueError('Invalid quota')
    return {k:max(0,per_document-v) for k,v in document_counts(hits).items()}


def document_selection_changes(before,after):
    a,b=map(document_counts,(before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}


def diverse_context(hits,*,max_bytes=65536,**options):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError('Invalid context budget')
    rows=diverse_hits(hits,**options);result=[];total=0
    for row in rows:
        text=row.get('text')
        if not isinstance(text,str): raise ValueError('Invalid evidence text')
        size=len(text.encode())
        if total+size>max_bytes: continue
        result.append(row);total+=size
    return {'hits':result,'bytes':total}

def document_ids(hits,**options):
    return tuple(sorted(document_counts(hits,**options)))

def document_selection_ids(hits,**options):
    return tuple(r['id'] for r in diverse_hits(hits,**options))

def document_missing_ids(hits,required,**options):
    if not isinstance(required,(tuple,list)) or len(required)>1000 or any(not _valid_identity(v) for v in required): raise ValueError('Invalid documents')
    return tuple(v for v in dict.fromkeys(required) if v not in document_counts(hits,**options))

def document_select(hits,documents,*,maximum=1000):
    if not isinstance(documents,(list,tuple)) or len(documents)>1000 or any(not _valid_identity(v) for v in documents): raise ValueError('Invalid documents')
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(hits,maximum+1));document_counts(rows,maximum=maximum)
    return tuple(dict(r) for r in rows if r['document'] in documents)

def document_quota_violations(hits,per_document):
    if type(per_document) is not int or not 1<=per_document<=100: raise ValueError('Invalid quota')
    return {k:v for k,v in document_counts(hits).items() if v>per_document}

def document_require_quota(hits,per_document):
    if document_quota_violations(hits,per_document): raise ValueError('Document quota exceeded')
    return True

def document_selection_coverage(hits,required,**options):
    selected=diverse_hits(hits,**options);missing=document_missing_ids(selected,required)
    return {'documents':document_ids(selected),'missing':missing,'ready':not missing}

def document_require_selection(hits,required,**options):
    selected=diverse_hits(hits,**options)
    if document_missing_ids(selected,required): raise LookupError('Required document missing')
    return selected

def document_selection_digest(hits,**options):
    import hashlib,json
    return hashlib.sha256(json.dumps(document_selection_ids(hits,**options),separators=(',',':')).encode()).hexdigest()

def document_context_report(hits,**options):
    result=diverse_context(hits,**options)
    return {'bytes':result['bytes'],'count':len(result['hits']),'documents':document_ids(result['hits'])}

def source_quota_policy(quotas,default=1):
    if not isinstance(quotas,dict) or len(quotas)>1000 or type(default) is not int or not 0<=default<=100 or any(not _valid_identity(k) or type(v) is not int or not 0<=v<=100 for k,v in quotas.items()):raise ValueError("Invalid source quotas")
    return {"quotas":dict(quotas),"default":default}

def source_hit_inventory(hits,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid inventory")
    rows=tuple(islice(hits,maximum+1))
    if len(rows)>maximum:raise ValueError("Inventory exceeded")
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or not all(_valid_identity(row.get(k)) for k in ("id","document","source")) or row["id"] in seen or type(row.get("score")) not in (int,float) or not isfinite(row["score"]) or not -1<=row["score"]<=1:raise ValueError("Invalid hit")
        seen.add(row["id"])
    return tuple(dict(v) for v in rows)

def source_quota_hits(hits,policy,*,limit=5,per_document=1,threshold=-1,maximum=1000):
    policy=source_quota_policy(**policy)
    if type(limit) is not int or not 1<=limit<=100 or type(per_document) is not int or not 1<=per_document<=limit or type(threshold) not in (int,float) or not isfinite(threshold) or not -1<=threshold<=1:raise ValueError("Invalid selection")
    rows=source_hit_inventory(hits,maximum=maximum);sources={};documents={};result=[]
    for row in sorted(rows,key=lambda v:(-v["score"],v["id"])):
        s,d=row["source"],row["document"]
        if row["score"]<threshold or sources.get(s,0)>=policy["quotas"].get(s,policy["default"]) or documents.get(d,0)>=per_document:continue
        result.append(row);sources[s]=sources.get(s,0)+1;documents[d]=documents.get(d,0)+1
        if len(result)==limit:break
    return tuple(result)

def source_counts(hits,**options):
    from collections import Counter
    return dict(Counter(r["source"] for r in source_hit_inventory(hits,**options)))

def source_quota_report(hits,policy,**options):
    rows=source_quota_hits(hits,policy,**options)
    return {"hits":rows,"sources":source_counts(rows),"documents":document_counts(rows)}

def source_require_coverage(hits,policy,minimum,**options):
    if type(minimum) is not int or not 1<=minimum<=100:raise ValueError("Invalid minimum")
    report=source_quota_report(hits,policy,**options)
    if len(report["sources"])<minimum:raise LookupError("Insufficient sources")
    return report["hits"]

def source_quota_authorized(hits,policy,*,actor,authorize,**options):
    from .orm_tools import sync_call
    rows=source_hit_inventory(hits,maximum=options.get("maximum",1000))
    if actor is None or not callable(authorize):raise PermissionError("Retrieval denied")
    return source_quota_hits((r for r in rows if sync_call(authorize,actor,r["source"],r["id"]) is True),policy,**options)

def source_quota_remaining(hits,policy):
    policy=source_quota_policy(**policy)
    return {k:max(0,policy["quotas"].get(k,policy["default"])-n) for k,n in source_counts(hits).items()}

def source_quota_violations(hits,policy):
    policy=source_quota_policy(**policy)
    return {k:n for k,n in source_counts(hits).items() if n>policy["quotas"].get(k,policy["default"])}

def source_quota_context(hits,policy,*,max_bytes=65536,**options):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid budget")
    result=[];total=0
    for r in source_quota_hits(hits,policy,**options):
        if not isinstance(r.get("text"),str):raise ValueError("Invalid text")
        size=len(r["text"].encode())
        if total+size<=max_bytes:result.append(r);total+=size
    return {"hits":tuple(result),"bytes":total}
