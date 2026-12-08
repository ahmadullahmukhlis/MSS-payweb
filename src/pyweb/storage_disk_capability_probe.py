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
