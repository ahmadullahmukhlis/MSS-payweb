"""Compare checksum inventories without reading or deleting storage objects."""
import re

def _validate(rows,maximum):
    if not isinstance(rows,dict) or len(rows)>maximum:
        raise ValueError("Invalid manifest")
    for name,row in rows.items():
        if not isinstance(name,str) or not 1<=len(name)<=1024 or not isinstance(row,dict) or set(row)!={"size","sha256"}:
            raise ValueError("Invalid manifest entry")
        if type(row["size"]) is not int or not 0<=row["size"]<=2**63-1 or not isinstance(row["sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",row["sha256"]):
            raise ValueError("Invalid manifest metadata")

def manifest_delta(before,after,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid inventory limit")
    _validate(before,maximum)
    _validate(after,maximum)
    common=before.keys()&after.keys()
    return {"added":tuple(sorted(after.keys()-before.keys())),
            "removed":tuple(sorted(before.keys()-after.keys())),
            "changed":tuple(sorted(k for k in common if before[k]!=after[k])),
            "unchanged":tuple(sorted(k for k in common if before[k]==after[k])),
            "net_bytes":sum(v["size"] for v in after.values())-sum(v["size"] for v in before.values())}

def delta_uploads(before,after,**options):
    d=manifest_delta(before,after,**options)
    return tuple(sorted((*d['added'],*d['changed'])))

def delta_removals(before,after,**options):
    return manifest_delta(before,after,**options)['removed']

def delta_transfer_bytes(before,after,**options):
    return sum(after[k]['size'] for k in delta_uploads(before,after,**options))

def delta_reclaimed_bytes(before,after,**options):
    d=manifest_delta(before,after,**options)
    return sum(before[k]['size'] for k in (*d['removed'],*d['changed']))

def delta_is_empty(before,after,**options):
    d=manifest_delta(before,after,**options)
    return not (d['added'] or d['removed'] or d['changed'])

def delta_plan(before,after,**options):
    d=manifest_delta(before,after,**options)
    return {'upload':delta_uploads(before,after,**options),'remove':d['removed'],'transfer_bytes':delta_transfer_bytes(before,after,**options),'net_bytes':d['net_bytes']}

def require_transfer_budget(before,after,*,max_bytes,**options):
    if type(max_bytes) is not int or max_bytes<0: raise ValueError('Invalid transfer budget')
    plan=delta_plan(before,after,**options)
    if plan['transfer_bytes']>max_bytes: raise ValueError('Transfer budget exceeded')
    return plan

def delta_batches(before,after,*,batch_size=100,**options):
    if type(batch_size) is not int or not 1<=batch_size<=1000: raise ValueError('Invalid batch size')
    names=delta_uploads(before,after,**options)
    return tuple(names[i:i+batch_size] for i in range(0,len(names),batch_size))

def delta_conflicts(base,left,right,**options):
    a=manifest_delta(base,left,**options);b=manifest_delta(base,right,**options)
    changed_a=set((*a['added'],*a['removed'],*a['changed']));changed_b=set((*b['added'],*b['removed'],*b['changed']))
    return tuple(sorted(k for k in changed_a&changed_b if left.get(k)!=right.get(k)))

def delta_merge(base,left,right,**options):
    if delta_conflicts(base,left,right,**options): raise ValueError('Conflicting changes')
    result={k:v.copy() for k,v in base.items()}
    for current in (left,right):
        d=manifest_delta(base,current,**options)
        for k in d['removed']: result.pop(k,None)
        for k in (*d['added'],*d['changed']): result[k]=current[k].copy()
    return result


def manifest_inventory(rows,*,maximum=1000):
    manifest_delta({},rows,maximum=maximum)
    return {k:dict(v) for k,v in rows.items()}


def manifest_bytes(rows,*,maximum=1000):
    return sum(v['size'] for v in manifest_inventory(rows,maximum=maximum).values())


def manifest_digest(rows,*,maximum=1000):
    import hashlib,json
    return hashlib.sha256(json.dumps(manifest_inventory(rows,maximum=maximum),sort_keys=True,separators=(',',':')).encode()).hexdigest()


def manifest_select(rows,names,*,maximum=1000):
    rows=manifest_inventory(rows,maximum=maximum)
    if not isinstance(names,(list,tuple)) or len(names)>maximum or len(set(names))!=len(names) or not set(names)<=rows.keys():raise ValueError('Invalid selection')
    return {k:rows[k] for k in names}


def manifest_prefix(rows,prefix,*,maximum=1000):
    if not isinstance(prefix,str):raise TypeError('Expected prefix')
    return {k:v for k,v in manifest_inventory(rows,maximum=maximum).items() if k.startswith(prefix)}


def manifest_transfer_chunks(before,after,*,max_batch_bytes,maximum=1000):
    if type(max_batch_bytes) is not int or max_batch_bytes<1:raise ValueError('Invalid batch budget')
    names=delta_uploads(before,after,maximum=maximum);result=[];batch=[];size=0
    for k in names:
        n=after[k]['size']
        if n>max_batch_bytes:raise ValueError('Object exceeds batch budget')
        if batch and (size+n>max_batch_bytes or len(batch)>=100):result.append(tuple(batch));batch=[];size=0
        batch.append(k);size+=n
    if batch:result.append(tuple(batch))
    return tuple(result)


def manifest_duplicate_content(rows,*,maximum=1000):
    groups={}
    for k,v in manifest_inventory(rows,maximum=maximum).items():groups.setdefault((v['size'],v['sha256']),[]).append(k)
    return tuple(tuple(sorted(v)) for v in groups.values() if len(v)>1)


def manifest_require_unchanged(before,after,protected,*,maximum=1000):
    d=manifest_delta(before,after,maximum=maximum)
    if not isinstance(protected,(list,tuple)) or len(protected)>maximum or set(protected)&set((*d['changed'],*d['removed'])):raise ValueError('Protected object changed')
    return d


def manifest_transfer_report(before,after,*,max_batch_bytes,maximum=1000):
    chunks=manifest_transfer_chunks(before,after,max_batch_bytes=max_batch_bytes,maximum=maximum)
    return {'batches':chunks,'bytes':tuple(sum(after[k]['size'] for k in v) for v in chunks),'remove':delta_removals(before,after,maximum=maximum)}


def manifest_require_digest(rows,expected,*,maximum=1000):
    import hmac
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected):raise ValueError('Invalid digest')
    if not hmac.compare_digest(manifest_digest(rows,maximum=maximum),expected):raise ValueError('Manifest mismatch')
    return manifest_inventory(rows,maximum=maximum)
