def detect_content(prefix):
    if not isinstance(prefix,bytes): raise TypeError("Expected bytes")
    for signature,kind in ((b"\x89PNG\r\n\x1a\n","image/png"),(b"\xff\xd8\xff","image/jpeg"),(b"%PDF-","application/pdf"),(b"GIF87a","image/gif"),(b"GIF89a","image/gif"),(b"PK\x03\x04","application/zip")):
        if prefix.startswith(signature): return kind
    return None

def matches_content(prefix, allowed):
    kind=detect_content(prefix)
    return kind is not None and kind in allowed

def signature_types():
    return ("image/png","image/jpeg","application/pdf","image/gif","application/zip")

def signature_policy(allowed):
    if not isinstance(allowed,(list,tuple)) or not allowed or len(allowed)>100 or any(v not in signature_types() for v in allowed): raise ValueError("Invalid content types")
    return tuple(dict.fromkeys(allowed))

def signature_require(prefix,allowed):
    allowed=signature_policy(allowed)
    result=detect_content(prefix)
    if result not in allowed: raise ValueError("Content signature rejected")
    return result

def signature_read(stream,*,maximum=16,preserve_position=True):
    if type(maximum) is not int or not 8<=maximum<=4096 or type(preserve_position) is not bool: raise ValueError("Invalid inspection policy")
    position=stream.tell() if preserve_position else None
    try:
        prefix=bytearray()
        while len(prefix)<maximum:
            remaining=maximum-len(prefix)
            chunk=stream.read(remaining)
            if not isinstance(chunk,bytes) or len(chunk)>remaining:raise ValueError("Invalid binary prefix")
            if not chunk:break
            prefix.extend(chunk)
        return bytes(prefix)
    finally:
        if preserve_position: stream.seek(position)

def signature_stream(stream,*,preserve_position=True):
    return detect_content(signature_read(stream,preserve_position=preserve_position))

def signature_file(path):
    with open(path,"rb") as stream: return signature_stream(stream,preserve_position=False)

def signature_extension(filename):
    from pathlib import PurePath
    if not isinstance(filename,str) or not filename or len(filename)>255 or any(c in filename for c in ("/","\\","\x00")): raise ValueError("Invalid filename")
    return PurePath(filename).suffix.lower()

def signature_expected_type(filename):
    return {".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".pdf":"application/pdf",".gif":"image/gif",".zip":"application/zip"}.get(signature_extension(filename))

def signature_upload(filename,prefix,allowed):
    detected=signature_require(prefix,allowed)
    if signature_expected_type(filename)!=detected: raise ValueError("Filename and signature mismatch")
    return detected

def signature_batch(rows,allowed,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid inspection budget")
    allowed=signature_policy(allowed)
    rows=tuple(islice(rows,maximum+1))
    if len(rows)>maximum: raise ValueError("Too many uploads")
    result={}
    for filename,prefix in rows:
        if filename in result: raise ValueError("Duplicate filename")
        result[filename]=signature_upload(filename,prefix,allowed)
    return result
