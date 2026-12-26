from dataclasses import dataclass
import re
@dataclass(frozen=True)
class ManifestEntry:
    key: str
    size: int
    digest: str
    def __post_init__(self):
        if not isinstance(self.key,str) or not self.key or type(self.size) is not int or self.size<0 or not isinstance(self.digest,str) or not re.fullmatch(r"[0-9a-f]{64}",self.digest):
            raise ValueError("Invalid manifest entry")
def compare_manifests(before,after):
    def index(entries):
        result={}
        for number,entry in enumerate(entries):
            if number>=100000:raise ValueError('Manifest exceeds budget')
            if not isinstance(entry,ManifestEntry) or entry.key in result: raise ValueError("Invalid or duplicate entry")
            result[entry.key]=entry
        return result
    a,b=index(before),index(after)
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}


def manifest_report(before,after):
    from itertools import islice
    a,b=tuple(islice(before,100001)),tuple(islice(after,100001))
    changes=compare_manifests(a,b)
    unchanged=tuple(sorted({row.key for row in a}&{row.key for row in b}-set(changes["changed"])))
    return {**changes,"unchanged":unchanged,"byte_delta":sum(row.size for row in b)-sum(row.size for row in a)}

def manifest_index(entries,*,maximum=100000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000: raise ValueError("Invalid manifest budget")
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,ManifestEntry) for v in rows): raise ValueError("Invalid manifest")
    result={v.key:v for v in rows}
    if len(result)!=len(rows): raise ValueError("Duplicate key")
    return result

def manifest_bytes(entries):
    return sum(v.size for v in manifest_index(entries).values())

def manifest_documents(entries):
    return tuple({"key":v.key,"size":v.size,"digest":v.digest} for v in manifest_index(entries).values())

def manifest_from_documents(rows):
    from itertools import islice
    rows=tuple(islice(rows,100001))
    if len(rows)>100000 or any(not isinstance(v,dict) or set(v)!={"key","size","digest"} for v in rows): raise ValueError("Invalid manifest documents")
    return tuple(manifest_index(ManifestEntry(**v) for v in rows).values())

def manifest_select(entries,keys):
    if not isinstance(keys,(list,tuple)) or len(keys)>100000: raise ValueError("Invalid key selection")
    index=manifest_index(entries)
    return tuple(index[k] for k in dict.fromkeys(keys) if k in index)

def manifest_merge(left,right):
    a,b=map(manifest_index,(left,right))
    if a.keys()&b.keys(): raise ValueError("Duplicate object key")
    return tuple(manifest_index((*a.values(),*b.values())).values())

def manifest_require(entries,keys):
    if not isinstance(keys,(list,tuple)) or len(keys)>100000: raise ValueError("Invalid required keys")
    index=manifest_index(entries)
    if any(k not in index for k in keys): raise ValueError("Missing object")
    return tuple(index[k] for k in dict.fromkeys(keys))

def manifest_transfer_plan(before,after):
    a,b=map(manifest_index,(before,after))
    diff=compare_manifests(a.values(),b.values())
    upload=tuple(b[k] for k in sorted((*diff["added"],*diff["changed"])))
    return {"upload":upload,"delete":diff["removed"],"upload_bytes":sum(v.size for v in upload)}

def manifest_verify_bytes(entry,data):
    import hashlib,hmac
    if not isinstance(entry,ManifestEntry) or not isinstance(data,bytes): raise TypeError("Invalid object")
    return len(data)==entry.size and hmac.compare_digest(hashlib.sha256(data).hexdigest(),entry.digest)

def manifest_entry_from_bytes(key,data):
    import hashlib
    if not isinstance(data,bytes): raise TypeError("Expected bytes")
    return ManifestEntry(key,len(data),hashlib.sha256(data).hexdigest())

def manifest_stream_entry(key,source,*,maximum=1073741824,chunk_size=65536):
    import hashlib
    from .filesystem_object_key_policy import object_key
    object_key(key)
    if type(maximum) is not int or not 0<=maximum<=2**40 or type(chunk_size) is not int or not 1<=chunk_size<=1048576:raise ValueError("Invalid stream budget")
    digest=hashlib.sha256();size=0
    while True:
        chunk=source.read(chunk_size)
        if not isinstance(chunk,bytes) or len(chunk)>chunk_size:raise ValueError("Invalid binary stream")
        if not chunk:break
        size+=len(chunk)
        if size>maximum:raise ValueError("Object exceeds budget")
        digest.update(chunk)
    return ManifestEntry(key,size,digest.hexdigest())

def manifest_verify_stream(entry,source,*,chunk_size=65536):
    import hmac
    if not isinstance(entry,ManifestEntry):raise TypeError("Expected manifest entry")
    try:actual=manifest_stream_entry(entry.key,source,maximum=entry.size,chunk_size=chunk_size)
    except ValueError:return False
    return actual.size==entry.size and hmac.compare_digest(actual.digest,entry.digest)

def manifest_canonical_digest(entries):
    import json,hashlib
    rows=sorted(manifest_documents(entries),key=lambda r:r["key"])
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def manifest_require_digest(entries,expected):
    import hmac
    if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected) or not hmac.compare_digest(manifest_canonical_digest(entries),expected):raise ValueError("Manifest changed")
    return True

def manifest_authorized_plan(before,after,*,actor,authorize):
    from .orm_tools import sync_call
    from .filesystem_object_key_policy import object_key
    plan=manifest_transfer_plan(before,after)
    if actor is None or not callable(authorize):raise PermissionError("Transfer denied")
    if any(sync_call(authorize,actor,"upload",object_key(v.key)) is not True for v in plan["upload"]) or any(sync_call(authorize,actor,"delete",object_key(k)) is not True for k in plan["delete"]):raise PermissionError("Transfer denied")
    return plan

def manifest_upload_budget(plan,*,max_objects,max_bytes):
    if type(max_objects) is not int or not 0<=max_objects<=100000 or type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid upload budget")
    entries=manifest_index(plan["upload"])
    if len(entries)>max_objects or sum(v.size for v in entries.values())>max_bytes:raise ValueError("Upload budget exceeded")
    return plan

def manifest_verify_inventory(entries,open_object,*,maximum=1000,max_total=1073741824):
    from .orm_tools import sync_call
    from .filesystem_object_key_policy import object_key
    rows=manifest_index(entries,maximum=maximum)
    if type(max_total) is not int or max_total<0 or sum(v.size for v in rows.values())>max_total:raise ValueError("Verification budget exceeded")
    report={}
    for key,entry in rows.items():
        object_key(key)
        try:
            with sync_call(open_object,key) as source:report[key]=manifest_verify_stream(entry,source)
        except FileNotFoundError:report[key]=False
    return report

def manifest_verification_report(results):
    if not isinstance(results,dict) or any(type(v) is not bool for v in results.values()):raise ValueError("Invalid results")
    return {"verified":tuple(k for k,v in results.items() if v),"failed":tuple(k for k,v in results.items() if not v),"complete":all(results.values())}

def manifest_require_verified(results):
    report=manifest_verification_report(results)
    if not report["complete"]:raise ValueError("Object integrity verification failed")
    return report

def manifest_verified_upload(plan,open_object,publish,*,max_objects=100,max_bytes=10485760):
    from .orm_tools import sync_call
    from .filesystem_object_key_policy import object_key
    entries=manifest_upload_budget(plan,max_objects=max_objects,max_bytes=max_bytes)["upload"]
    # Stage the same bytes that are verified, avoiding a second source read.
    staged=[]
    for entry in entries:
        object_key(entry.key)
        with sync_call(open_object,entry.key) as source:data=source.read(entry.size+1)
        if not manifest_verify_bytes(entry,data):raise ValueError("Object integrity verification failed")
        staged.append((entry.key,data))
    return tuple(sync_call(publish,key,data) for key,data in staged)


def manifest_canonical_documents(entries):
    return tuple(sorted(manifest_documents(entries),key=lambda v:v['key']))

def manifest_fingerprint(entries):
    import hashlib,json
    return hashlib.sha256(json.dumps(manifest_canonical_documents(entries),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def manifest_require_fingerprint(entries,expected):
    import hmac
    rows=tuple(manifest_index(entries).values())
    if not isinstance(expected,str) or not hmac.compare_digest(manifest_fingerprint(rows),expected): raise ValueError('Manifest fingerprint mismatch')
    return rows

def manifest_revision(before,after):
    a,b=map(manifest_index,(before,after));diff=compare_manifests(a.values(),b.values())
    return {'base':manifest_fingerprint(a.values()),'target':manifest_fingerprint(b.values()),'delete':diff['removed'],'put':tuple(b[k] for k in (*diff['added'],*diff['changed']))}

def manifest_apply_revision(entries,revision):
    if not isinstance(revision,dict) or set(revision)!={'base','target','delete','put'}: raise ValueError('Invalid revision')
    a=manifest_index(manifest_require_fingerprint(entries,revision['base']));puts=manifest_index(revision['put']);deletes=revision['delete']
    if not isinstance(deletes,(list,tuple)) or len(deletes)>100000 or any(k not in a for k in deletes) or len(set(deletes))!=len(deletes) or set(deletes)&puts.keys(): raise ValueError('Invalid deletion')
    for k in deletes: del a[k]
    a.update(puts)
    return manifest_require_fingerprint(a.values(),revision['target'])

def manifest_require_capacity(entries,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid capacity')
    size=manifest_bytes(entries)
    if size>maximum: raise ValueError('Capacity exceeded')
    return maximum-size

def manifest_content_groups(entries):
    result={}
    for v in manifest_index(entries).values(): result.setdefault((v.digest,v.size),[]).append(v.key)
    return {k:tuple(sorted(v)) for k,v in result.items()}

def manifest_duplicate_bytes(entries):
    return sum(size*(len(keys)-1) for (_,size),keys in manifest_content_groups(entries).items())

def manifest_verify_bytes_inventory(entries,read,*,max_bytes=104857600):
    if not callable(read): raise TypeError('Expected reader')
    rows=tuple(manifest_index(entries).values());manifest_require_capacity(rows,max_bytes)
    return tuple(v.key for v in rows if not manifest_verify_bytes(v,read(v.key)))

def manifest_require_inventory(entries,read,**options):
    rows=tuple(manifest_index(entries).values())
    if manifest_verify_bytes_inventory(rows,read,**options): raise ValueError('Object verification failed')
    return manifest_fingerprint(rows)


async def manifest_verify_async_stream(entry,source,*,chunk_size=65536,max_chunks=100000):
    """Verify an async binary reader without buffering an entire object."""
    import hashlib,hmac
    from .filesystem_object_key_policy import object_key
    if not isinstance(entry,ManifestEntry):raise TypeError("Expected manifest entry")
    object_key(entry.key)
    if type(chunk_size) is not int or not 1<=chunk_size<=1048576 or type(max_chunks) is not int or not 1<=max_chunks<=1000000:
        raise ValueError("Invalid verification budget")
    digest=hashlib.sha256()
    total=count=0
    while True:
        requested=min(chunk_size,entry.size-total+1)
        data=await source.read(requested)
        if not isinstance(data,bytes) or len(data)>requested:
            raise ValueError("Invalid binary stream")
        if not data:break
        count+=1
        if count>max_chunks or total+len(data)>entry.size:return False
        total+=len(data)
        digest.update(data)
    return total==entry.size and hmac.compare_digest(digest.hexdigest(),entry.digest)
