import hashlib

def manifest(storage,names,*,max_bytes=104857600):
    names=tuple(dict.fromkeys(names))
    if len(names)>1000 or type(max_bytes) is not int or max_bytes<1:raise ValueError("Invalid manifest bounds")
    results={}
    total=0
    for name in names:
        digest=hashlib.sha256()
        size=0
        with storage.open_read(name) as stream:
            for chunk in iter(lambda:stream.read(65536),b""):
                size+=len(chunk)
                total+=len(chunk)
                if total>max_bytes:raise ValueError("Manifest byte budget exceeded")
                digest.update(chunk)
        results[name]={"size":size,"sha256":digest.hexdigest()}
    return results

def verify(storage,expected,**options):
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
