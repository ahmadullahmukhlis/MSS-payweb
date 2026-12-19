def copy_bounded(storage,source,destination,*,max_bytes):
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid byte limit")
    if storage.path(source)==storage.path(destination):raise ValueError("Source equals destination")
    with storage.open_read(source) as stream:
        return storage.put_stream(destination,iter(lambda:stream.read(65536),b""),max_bytes=max_bytes)

def validate_copy_limit(max_bytes):
    if type(max_bytes) is not int or not 0<=max_bytes<=1073741824:
        raise ValueError("Invalid copy budget")
    return max_bytes

def copy_paths(storage,source,destination):
    a,b=storage.path(source),storage.path(destination)
    if a==b:raise ValueError("Source equals destination")
    return a,b

def source_size(storage,source):
    with storage.open_read(source) as stream:
        stream.seek(0,2)
        return stream.tell()

def copy_plan(storage,source,destination,*,max_bytes):
    validate_copy_limit(max_bytes);copy_paths(storage,source,destination)
    size=source_size(storage,source)
    return {"bytes":size,"limit":max_bytes,"fits":size<=max_bytes}

def require_copy_plan(storage,source,destination,*,max_bytes):
    plan=copy_plan(storage,source,destination,max_bytes=max_bytes)
    if not plan["fits"]:raise ValueError("Copy exceeds budget")
    return plan

def copy_checked(storage,source,destination,*,max_bytes):
    require_copy_plan(storage,source,destination,max_bytes=max_bytes)
    return copy_bounded(storage,source,destination,max_bytes=max_bytes)

def copy_authorized(storage,source,destination,*,actor,authorize,max_bytes):
    if actor is None or not callable(authorize) or authorize(actor,source,destination) is not True:
        raise PermissionError("Copy denied")
    return copy_checked(storage,source,destination,max_bytes=max_bytes)

def copy_batch_plan(storage,pairs,*,max_bytes,max_total):
    validate_copy_limit(max_total)
    if not isinstance(pairs,(list,tuple)) or not 1<=len(pairs)<=100:raise ValueError("Invalid batch")
    paths=[copy_paths(storage,a,b) for a,b in pairs]
    if len({b for a,b in paths})!=len(paths) or {a for a,b in paths}&{b for a,b in paths}:raise ValueError("Conflicting copy paths")
    plans=tuple(require_copy_plan(storage,a,b,max_bytes=max_bytes) for a,b in pairs)
    if sum(p["bytes"] for p in plans)>max_total:raise ValueError("Batch exceeds budget")
    return plans

def copy_batch_report(storage,pairs,**limits):
    plans=copy_batch_plan(storage,pairs,**limits)
    return {"count":len(plans),"bytes":sum(p["bytes"] for p in plans),"plans":plans}

def copy_digest(storage,source,destination,*,max_bytes,expected):
    from .storage_upload_digest_validation import put_verified
    require_copy_plan(storage,source,destination,max_bytes=max_bytes)
    with storage.open_read(source) as stream:
        return put_verified(storage,destination,iter(lambda:stream.read(65536),b""),expected,max_bytes=max_bytes)
