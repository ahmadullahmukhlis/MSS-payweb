import hashlib
import re
from itertools import islice
from collections.abc import Mapping

def manifest(storage,names,*,max_bytes=104857600):
    if isinstance(names,(str,bytes)) or type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid manifest bounds")
    raw=tuple(islice(names,1001))
    if len(raw)>1000 or any(not isinstance(n,str) or not n or len(n)>4096 for n in raw):raise ValueError("Invalid manifest names")
    names=tuple(dict.fromkeys(raw))
    results={};total=0
    for name in names:
        digest=hashlib.sha256();size=0
        with storage.open_read(name) as stream:
            while True:
                requested=min(65536,max_bytes-total+1)
                chunk=stream.read(requested)
                if not isinstance(chunk,bytes) or len(chunk)>requested:
                    raise ValueError("Invalid manifest stream read")
                if not chunk:break
                size+=len(chunk);total+=len(chunk)
                if total>max_bytes:raise ValueError("Manifest byte budget exceeded")
                digest.update(chunk)
        results[name]={"size":size,"sha256":digest.hexdigest()}
    return results

def verify(storage,expected,**options):
    if not isinstance(expected,Mapping) or len(expected)>1000:raise ValueError("Invalid manifest")
    for name,row in expected.items():
        if not isinstance(name,str) or not name or not isinstance(row,dict) or set(row)!={"size","sha256"} or type(row["size"]) is not int or row["size"]<0 or not isinstance(row["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",row["sha256"]):raise ValueError("Invalid manifest entry")
    actual=manifest(storage,expected.keys(),**options)
    return sorted(name for name in expected if actual[name]!=expected[name])

def validate_manifest(value):
    import re
    if not isinstance(value,dict) or len(value)>1000:raise ValueError("Invalid manifest")
    for name,item in value.items():
        if not isinstance(name,str) or not name or not isinstance(item,dict) or set(item)!={"size","sha256"} or type(item["size"]) is not int or item["size"]<0 or not isinstance(item["sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",item["sha256"]):raise ValueError("Invalid manifest entry")
    return value

def manifest_size(value):
    return sum(item["size"] for item in validate_manifest(value).values())

def manifest_digest(value):
    import json
    return hashlib.sha256(json.dumps(validate_manifest(value),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def select_manifest(value,names):
    validate_manifest(value)
    return {name:value[name].copy() for name in names}

def compare_manifests(previous,current):
    validate_manifest(previous);validate_manifest(current)
    common=previous.keys() & current.keys()
    return {"added":sorted(current.keys()-previous.keys()),"removed":sorted(previous.keys()-current.keys()),"changed":sorted(k for k in common if previous[k]!=current[k]),"unchanged":sorted(k for k in common if previous[k]==current[k])}

def changed_bytes(previous,current):
    changes=compare_manifests(previous,current)
    return sum(current[k]["size"] for k in changes["added"]+changes["changed"])

def merge_manifests(*values):
    result={}
    for value in values:
        for key,item in validate_manifest(value).items():
            if key in result and result[key]!=item:raise ValueError("Conflicting manifest entries")
            result[key]=item.copy()
    return validate_manifest(result)

def duplicate_content(value):
    groups={}
    for name,item in validate_manifest(value).items():groups.setdefault((item["sha256"],item["size"]),[]).append(name)
    return tuple(sorted(tuple(sorted(names)) for names in groups.values() if len(names)>1))

def manifest_report(storage,expected,**options):
    validate_manifest(expected)
    actual=manifest(storage,expected.keys(),**options)
    return compare_manifests(expected,actual)

def manifest_matches(storage,expected,**options):
    try:return not manifest_report(storage,expected,**options)["changed"]
    except (FileNotFoundError,KeyError):return False

def manifest_subset_digest(value,names):
    return manifest_digest(select_manifest(value,names))

def manifest_require_digest(value,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(manifest_digest(value),digest): raise ValueError('Manifest digest mismatch')
    return value

def manifest_delta(previous,current):
    changes=compare_manifests(previous,current)
    return {'base':manifest_digest(previous),'target':manifest_digest(current),'remove':changes['removed'],'upsert':select_manifest(current,changes['added']+changes['changed'])}

def manifest_apply_delta(previous,delta):
    if not isinstance(delta,dict) or set(delta)!={'base','target','remove','upsert'}: raise ValueError('Invalid delta')
    manifest_require_digest(previous,delta['base'])
    remove=delta['remove'];upsert=validate_manifest(delta['upsert'])
    if not isinstance(remove,list) or len(remove)>1000 or any(not isinstance(k,str) or k not in previous for k in remove) or len(set(remove))!=len(remove) or set(remove)&upsert.keys(): raise ValueError('Invalid removals')
    result={k:v.copy() for k,v in previous.items() if k not in remove}
    result.update({k:v.copy() for k,v in upsert.items()})
    return manifest_require_digest(result,delta['target'])

def manifest_transfer_budget(previous,current,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid budget')
    size=changed_bytes(previous,current)
    if size>maximum: raise ValueError('Transfer budget exceeded')
    return maximum-size

def manifest_verify_entry(storage,name,entry,*,max_bytes=104857600):
    return not verify(storage,{name:entry},max_bytes=max_bytes)

def manifest_require_storage(storage,expected,**options):
    changed=verify(storage,expected,**options)
    if changed: raise ValueError('Storage checksum mismatch')
    return manifest_digest(expected)

def manifest_content_index(value):
    result={}
    for name,item in validate_manifest(value).items(): result.setdefault((item['sha256'],item['size']),[]).append(name)
    return {k:tuple(sorted(v)) for k,v in result.items()}

def manifest_reuse_plan(previous,current):
    index=manifest_content_index(previous)
    return {k:index[(v['sha256'],v['size'])][0] for k,v in validate_manifest(current).items() if (v['sha256'],v['size']) in index}

def manifest_reconcile_report(previous,current):
    changes=compare_manifests(previous,current)
    return {'changes':changes,'transfer_bytes':changed_bytes(previous,current),'removed_bytes':sum(previous[k]['size'] for k in changes['removed']),'reusable':manifest_reuse_plan(previous,current)}


def verify_inventory(storage,expected,*,max_bytes=104857600,actor,authorize):
    """Verify every authorized object, distinguishing missing and changed files.

    This is a point-in-time read of each object, not a transactional disk snapshot.
    Other read errors and budget failures propagate rather than imply integrity.
    """
    from .orm_tools import sync_call
    if type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid manifest budget")
    validate_manifest(expected)
    if actor is None or not callable(authorize):raise PermissionError("Manifest access denied")
    snapshot={name:dict(row) for name,row in expected.items()}
    for name in snapshot:
        if sync_call(authorize,actor,name) is not True:raise PermissionError("Manifest access denied")
    used=0;matched=[];changed=[];missing=[]
    for name,row in snapshot.items():
        digest=hashlib.sha256();size=0
        try:stream=storage.open_read(name)
        except FileNotFoundError:
            missing.append(name);continue
        with stream:
            while True:
                requested=min(65536,max_bytes-used+1)
                chunk=stream.read(requested)
                if not isinstance(chunk,bytes) or len(chunk)>requested:
                    raise ValueError("Invalid manifest stream read")
                if not chunk:break
                size+=len(chunk);used+=len(chunk)
                if used>max_bytes:raise ValueError("Manifest byte budget exceeded")
                digest.update(chunk)
        (matched if row=={"size":size,"sha256":digest.hexdigest()} else changed).append(name)
    return {"matched":tuple(matched),"changed":tuple(changed),"missing":tuple(missing),
            "bytes_read":used,"verified":not changed and not missing}
