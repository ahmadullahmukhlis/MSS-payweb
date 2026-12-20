import secrets,hashlib

def verify_storage(storage,*,payload=b"mss-payweb-storage-probe",name_factory=None):
    if not isinstance(payload,bytes) or not 1<=len(payload)<=65536 or (name_factory is not None and not callable(name_factory)):raise ValueError("Invalid probe policy")
    name="probe-"+secrets.token_hex(16) if name_factory is None else name_factory()
    if not isinstance(name,str) or not name.startswith("probe-") or not 7<=len(name)<=128 or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in name):raise ValueError("Invalid probe name")
    if storage.exists(name):raise RuntimeError("Probe collision")
    created=False
    try:
        storage.put(name,payload,overwrite=False)
        created=True
        with storage.open_read(name) as stream:actual=stream.read(len(payload)+1)
        if actual!=payload:raise RuntimeError("Storage round trip failed")
        storage.delete(name)
        if storage.exists(name):raise RuntimeError("Storage deletion failed")
        created=False
        return {"bytes":len(payload),"sha256":hashlib.sha256(payload).hexdigest()}
    finally:
        if created and storage.exists(name):storage.delete(name)

def missing_operations(storage):
    return tuple(n for n in ("exists","put","open_read","delete") if not callable(getattr(storage,n,None)))

def validate_probe_payload(payload):
    if not isinstance(payload,bytes) or not 1<=len(payload)<=65536:raise ValueError("Invalid probe payload")
    return payload

def probe_payload(storage,payload):
    return verify_storage(storage,payload=validate_probe_payload(payload))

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

def probe_name():
    return "probe-"+secrets.token_hex(16)

def random_probe_payload(size=32):
    if type(size) is not int or not 1<=size<=65536:raise ValueError("Invalid probe size")
    return secrets.token_bytes(size)

def roundtrip_probe(storage,payload):
    return verify_storage(storage,payload=validate_probe_payload(payload))

def required_operations(storage):
    return tuple(n for n in ("exists","put","open_read","delete") if not callable(getattr(storage,n,None)))

def probe_status(storage,*,size=32):
    payload=random_probe_payload(size);missing=required_operations(storage)
    if missing:return {"ready":False,"missing":missing}
    try:return {"ready":True,**roundtrip_probe(storage,payload)}
    except Exception as error:return {"ready":False,"error_type":type(error).__name__}

def probe_disks_sampled(disks,*,size=32):
    if not isinstance(disks,dict) or not 1<=len(disks)<=100 or any(not isinstance(k,str) or not k for k in disks):raise ValueError("Invalid disk selection")
    return {name:probe_status(storage,size=size) for name,storage in disks.items()}

def probe_report(disks,*,size=32):
    results=probe_disks_sampled(disks,size=size)
    return {"disks":results,"ready":not unready_disks(results),"unready":unready_disks(results)}

