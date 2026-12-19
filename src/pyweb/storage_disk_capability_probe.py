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

def missing_operations(storage):
    return tuple(n for n in ("exists","put","open_read","delete") if not callable(getattr(storage,n,None)))

def validate_probe_payload(payload):
    if not isinstance(payload,bytes) or not 1<=len(payload)<=65536:raise ValueError("Invalid probe payload")
    return payload

def probe_payload(storage,payload):
    validate_probe_payload(payload)
    name="probe-"+secrets.token_hex(16)
    if storage.exists(name):raise RuntimeError("Probe collision")
    try:
        storage.put(name,payload)
        with storage.open_read(name) as stream:actual=stream.read(len(payload)+1)
        if actual!=payload:raise RuntimeError("Storage round trip failed")
        storage.delete(name)
        if storage.exists(name):raise RuntimeError("Deletion failed")
        return {"bytes":len(payload),"sha256":hashlib.sha256(payload).hexdigest()}
    finally:
        if storage.exists(name):storage.delete(name)

def binary_probe(storage):
    return probe_payload(storage,bytes(range(256)))

def capability_report(storage):
    missing=missing_operations(storage)
    if missing:return {"ready":False,"missing":missing}
    try:
        return {"ready":True,"roundtrip":verify_storage(storage),"binary":binary_probe(storage)}
    except Exception as error:return {"ready":False,"error_type":type(error).__name__}

def validate_disks(disks):
    if not isinstance(disks,dict) or not 1<=len(disks)<=100 or any(not isinstance(n,str) or not n for n in disks):raise ValueError("Invalid disks")
    return dict(disks)

def probe_disks(disks):
    return {n:capability_report(d) for n,d in validate_disks(disks).items()}

def unready_disks(reports):
    return tuple(sorted(n for n,r in reports.items() if r.get("ready") is not True))

def require_ready_disks(reports):
    if not reports or unready_disks(reports):raise RuntimeError("Storage readiness failed")
    return reports

def fleet_report(disks):
    reports=probe_disks(disks);unready=unready_disks(reports)
    return {"disks":reports,"unready":unready,"ready":not unready}
