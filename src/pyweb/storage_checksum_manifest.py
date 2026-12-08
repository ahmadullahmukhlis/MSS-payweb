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
