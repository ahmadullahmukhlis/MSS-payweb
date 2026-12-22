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

def manifest_verify_inventory(entries,read,*,max_bytes=104857600):
    if not callable(read): raise TypeError('Expected reader')
    rows=tuple(manifest_index(entries).values());manifest_require_capacity(rows,max_bytes)
    return tuple(v.key for v in rows if not manifest_verify_bytes(v,read(v.key)))

def manifest_require_inventory(entries,read,**options):
    rows=tuple(manifest_index(entries).values())
    if manifest_verify_inventory(rows,read,**options): raise ValueError('Object verification failed')
    return manifest_fingerprint(rows)
