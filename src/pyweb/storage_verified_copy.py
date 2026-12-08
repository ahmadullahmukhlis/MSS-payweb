import hashlib

def verified_copy(storage,source,destination,expected,*,max_bytes=104857600):
    if source==destination:raise ValueError("Distinct paths required")
    digest=hashlib.sha256()
    with storage.open_read(source) as stream:
        def chunks():
            while chunk:=stream.read(65536):
                digest.update(chunk)
                yield chunk
            if digest.hexdigest()!=expected:raise ValueError("Digest mismatch")
        return storage.put_stream(destination,chunks(),max_bytes=max_bytes)
