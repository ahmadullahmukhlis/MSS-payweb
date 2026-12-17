import secrets,hashlib

def verify_storage(storage):
    name="probe-"+secrets.token_hex(16)
    payload=b"mss-payweb-storage-probe"
    if storage.exists(name):raise RuntimeError("Probe collision")
    try:
        storage.put(name,payload)
        with storage.open_read(name) as stream:actual=stream.read(len(payload)+1)
        if actual!=payload:raise RuntimeError("Storage round trip failed")
        storage.delete(name)
        if storage.exists(name):raise RuntimeError("Storage deletion failed")
        return {"bytes":len(payload),"sha256":hashlib.sha256(payload).hexdigest()}
    finally:
        if storage.exists(name):storage.delete(name)

def probe_name():
    return "probe-"+secrets.token_hex(16)

def validate_probe_payload(payload):
    if not isinstance(payload,bytes) or not 1<=len(payload)<=65536:raise ValueError("Invalid probe payload")
    return payload

def probe_payload(size=32):
    if type(size) is not int or not 1<=size<=65536:raise ValueError("Invalid probe size")
    return secrets.token_bytes(size)

def roundtrip_probe(storage,payload):
    payload=validate_probe_payload(payload);name=probe_name()
    if storage.exists(name):raise RuntimeError("Probe collision")
    try:
        storage.put(name,payload)
        with storage.open_read(name) as stream:actual=stream.read(len(payload)+1)
        if actual!=payload:raise RuntimeError("Storage round trip failed")
        storage.delete(name)
        if storage.exists(name):raise RuntimeError("Storage deletion failed")
        return {"bytes":len(payload),"sha256":hashlib.sha256(payload).hexdigest()}
    finally:
        if storage.exists(name):storage.delete(name)

def required_operations(storage):
    return tuple(n for n in ("exists","put","open_read","delete") if not callable(getattr(storage,n,None)))

def probe_status(storage,*,size=32):
    payload=probe_payload(size);missing=required_operations(storage)
    if missing:return {"ready":False,"missing":missing}
    try:return {"ready":True,**roundtrip_probe(storage,payload)}
    except Exception as error:return {"ready":False,"error_type":type(error).__name__}

def probe_disks(disks,*,size=32):
    if not isinstance(disks,dict) or not 1<=len(disks)<=100 or any(not isinstance(k,str) or not k for k in disks):raise ValueError("Invalid disk selection")
    return {name:probe_status(storage,size=size) for name,storage in disks.items()}

def unready_disks(results):
    return tuple(sorted(name for name,row in results.items() if row.get("ready") is not True))

def require_ready_disks(results):
    if unready_disks(results):raise RuntimeError("Storage readiness failed")
    return results

def probe_report(disks,*,size=32):
    results=probe_disks(disks,size=size)
    return {"disks":results,"ready":not unready_disks(results),"unready":unready_disks(results)}

