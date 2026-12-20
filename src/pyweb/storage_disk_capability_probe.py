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
