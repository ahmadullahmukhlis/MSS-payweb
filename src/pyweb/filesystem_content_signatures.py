def detect_content(prefix):
    if not isinstance(prefix,bytes): raise TypeError("Expected bytes")
    for signature,kind in ((b"\x89PNG\r\n\x1a\n","image/png"),(b"\xff\xd8\xff","image/jpeg"),(b"%PDF-","application/pdf"),(b"GIF87a","image/gif"),(b"GIF89a","image/gif"),(b"PK\x03\x04","application/zip")):
        if prefix.startswith(signature): return kind
    return None

def matches_content(prefix, allowed):
    kind=detect_content(prefix)
    return kind is not None and kind in allowed
