import hashlib
def transfer(source,destination,name,target,*,expected_sha256,max_bytes):
    if not isinstance(expected_sha256,str) or len(expected_sha256)!=64 or any(c not in "0123456789abcdef" for c in expected_sha256):raise ValueError("Invalid digest")
    if type(max_bytes) is not int or max_bytes<0:raise ValueError("Invalid limit")
    digest=hashlib.sha256()
    with source.open_read(name) as stream:
        def chunks():
            while True:
                data=stream.read(65536)
                if not data:break
                digest.update(data)
                yield data
            if digest.hexdigest()!=expected_sha256:raise ValueError("Digest mismatch")
        return destination.put_stream(target,chunks(),max_bytes=max_bytes)
