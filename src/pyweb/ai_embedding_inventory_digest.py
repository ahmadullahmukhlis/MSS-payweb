"""Compute deterministic fingerprints for bounded text/vector inventories."""
import hashlib
import json
from math import isfinite
from itertools import islice

def embedding_digest(records,*,dimension,maximum=1000,max_bytes=1048576):
    if any(type(v) is not int for v in (dimension,maximum,max_bytes)) or not 1<=dimension<=8192 or not 1<=maximum<=10000 or not 1<=max_bytes<=16777216:
        raise ValueError("Invalid embedding inventory policy")
    rows=list(islice(records,maximum+1))
    if len(rows)>maximum: raise ValueError("Inventory count exceeded")
    prepared={}
    used=0
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","text","vector"} or not isinstance(row["id"],str) or not 1<=len(row["id"])<=256 or row["id"] in prepared or not isinstance(row["text"],str) or not isinstance(row["vector"],(list,tuple)) or len(row["vector"])!=dimension or any(type(v) not in (int,float) or not isfinite(v) for v in row["vector"]):
            raise ValueError("Invalid embedding record")
        raw=json.dumps([row["id"],row["text"],list(row["vector"])],ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
        used+=len(raw)
        if used>max_bytes: raise ValueError("Inventory byte budget exceeded")
        prepared[row["id"]]=raw
    digest=hashlib.sha256(("pyweb:embedding:v1:"+str(dimension)+"\n").encode())
    for key in sorted(prepared): digest.update(prepared[key]+b"\n")
    return {"sha256":digest.hexdigest(),"count":len(prepared),"dimension":dimension}


def verify_embedding_digest(records,expected,*,dimension,maximum=1000,max_bytes=1048576):
    """Verify a trusted manifest against the supplied inventory; never return text."""
    import hmac
    import re
    if (not isinstance(expected,dict) or set(expected)!={"sha256","count","dimension"}
        or not isinstance(expected["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",expected["sha256"])
        or type(expected["count"]) is not int or not 0<=expected["count"]<=10000
        or type(expected["dimension"]) is not int or expected["dimension"]!=dimension):
        raise ValueError("Invalid embedding manifest")
    actual=embedding_digest(records,dimension=dimension,maximum=maximum,max_bytes=max_bytes)
    if actual["count"]!=expected["count"] or not hmac.compare_digest(actual["sha256"],expected["sha256"]):
        raise ValueError("Embedding inventory mismatch")
    return actual


def embedding_inventory(records,*,dimension,maximum=1000,max_bytes=1048576):
    from copy import deepcopy
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError('Invalid inventory limit')
    rows=tuple(islice(records,maximum+1));embedding_digest(rows,dimension=dimension,maximum=maximum,max_bytes=max_bytes)
    return {v['id']:deepcopy(v) for v in rows}


def embedding_record_digests(records,*,dimension,maximum=1000,max_bytes=1048576):
    rows=embedding_inventory(records,dimension=dimension,maximum=maximum,max_bytes=max_bytes)
    return {k:embedding_digest([v],dimension=dimension,max_bytes=max_bytes)['sha256'] for k,v in rows.items()}


def embedding_inventory_delta(before,after,**limits):
    a,b=(embedding_record_digests(v,**limits) for v in (before,after))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])),'unchanged':tuple(sorted(k for k in a.keys()&b.keys() if a[k]==b[k]))}


def embedding_inventory_subset(records,identities,**limits):
    rows=embedding_inventory(records,**limits)
    if not isinstance(identities,(list,tuple)) or len(set(identities))!=len(identities) or not set(identities)<=rows.keys():raise ValueError('Invalid selection')
    return tuple(rows[k] for k in identities)


def embedding_inventory_merge(left,right,**limits):
    a,b=(embedding_inventory(v,**limits) for v in (left,right))
    if a.keys()&b.keys():raise ValueError('Duplicate identity')
    return tuple(embedding_inventory((*a.values(),*b.values()),**limits).values())


def embedding_inventory_manifest(records,**limits):
    rows=embedding_inventory(records,**limits)
    return {'inventory':embedding_digest(rows.values(),**limits),'records':embedding_record_digests(rows.values(),**limits)}


def embedding_verify_manifest(records,manifest,**limits):
    if not isinstance(manifest,dict) or set(manifest)!={'inventory','records'}:raise ValueError('Invalid manifest')
    actual=embedding_inventory_manifest(records,**limits)
    if actual!=manifest:raise ValueError('Inventory mismatch')
    return actual['inventory']


def embedding_manifest_json(records,**limits):
    return json.dumps(embedding_inventory_manifest(records,**limits),sort_keys=True,separators=(',',':'))


def embedding_manifest_changes(before,after,**limits):
    delta=embedding_inventory_delta(before,after,**limits)
    return {'upsert':tuple(sorted((*delta['added'],*delta['changed']))),'delete':delta['removed'],'unchanged':delta['unchanged']}


def embedding_manifest_require_no_removals(before,after,**limits):
    plan=embedding_manifest_changes(before,after,**limits)
    if plan['delete']:raise ValueError('Unexpected embedding removals')
    return plan

def embedding_ids(records,**policy):
    return tuple(sorted(embedding_inventory(records,**policy)))

def embedding_count(records,**policy):
    return embedding_digest(records,**policy)['count']

def embedding_text_sizes(records,**policy):
    return {k:len(v['text'].encode('utf-8')) for k,v in embedding_inventory(records,**policy).items()}

def embedding_require_ids(records,required,**policy):
    if not isinstance(required,(tuple,list)) or len(required)>1000 or any(not isinstance(k,str) or not k for k in required): raise ValueError('Invalid identities')
    actual=embedding_ids(records,**policy)
    if not set(required)<=set(actual): raise ValueError('Missing embedding identity')
    return actual

def embedding_manifest_counts(before,after,**policy):
    return {k:len(v) for k,v in embedding_inventory_delta(before,after,**policy).items()}

def embedding_require_unchanged(before,after,**policy):
    delta=embedding_inventory_delta(before,after,**policy)
    if any(delta[k] for k in ('added','removed','changed')): raise ValueError('Inventory changed')
    return delta['unchanged']

def embedding_validate_manifest(manifest):
    import re
    if not isinstance(manifest,dict) or set(manifest)!={'inventory','records'}: raise ValueError('Invalid manifest')
    i,r=manifest['inventory'],manifest['records']
    if not isinstance(i,dict) or set(i)!={'sha256','count','dimension'} or type(i['count']) is not int or not 0<=i['count']<=10000 or type(i['dimension']) is not int or not 1<=i['dimension']<=8192 or not isinstance(i['sha256'],str) or not re.fullmatch(r'[a-f0-9]{64}',i['sha256']) or not isinstance(r,dict) or len(r)!=i['count'] or any(not isinstance(k,str) or not 1<=len(k)<=256 or not isinstance(v,str) or not re.fullmatch(r'[a-f0-9]{64}',v) for k,v in r.items()): raise ValueError('Invalid manifest')
    return {'inventory':dict(i),'records':dict(sorted(r.items()))}

def embedding_manifest_parse(raw,*,maximum=2097152):
    if type(maximum) is not int or not 1<=maximum<=16777216 or not isinstance(raw,str) or len(raw.encode())>maximum: raise ValueError('Manifest budget exceeded')
    def pairs(values):
        result={}
        for k,v in values:
            if k in result: raise ValueError('Duplicate manifest field')
            result[k]=v
        return result
    return embedding_validate_manifest(json.loads(raw,object_pairs_hook=pairs))

def embedding_manifest_diff(before,after):
    a,b=map(embedding_validate_manifest,(before,after))
    if a['inventory']['dimension']!=b['inventory']['dimension']: raise ValueError('Dimension mismatch')
    x,y=a['records'],b['records']
    return {'added':tuple(sorted(y.keys()-x.keys())),'removed':tuple(sorted(x.keys()-y.keys())),'changed':tuple(sorted(k for k in x.keys()&y.keys() if x[k]!=y[k]))}

def embedding_manifest_gate(records,raw,**policy):
    return embedding_verify_manifest(records,embedding_manifest_parse(raw),**policy)
