import re

def content_encodings(value, *, supported=("gzip","br","identity")):
    from itertools import islice
    if isinstance(supported,(str,bytes)):raise ValueError('Invalid encoding registry')
    supported=tuple(islice(supported,33))
    if len(supported)>32 or any(not isinstance(item,str) or not re.fullmatch(r'[a-z0-9_-]+',item) for item in supported):raise ValueError('Invalid encoding registry')
    if not isinstance(value,str) or len(value)>1024: raise ValueError("Invalid encoding header")
    if not value.strip(): return ()
    result=tuple(x.strip().lower() for x in value.split(","))
    if any(not re.fullmatch(r"[a-z0-9_-]+",x) or x not in supported for x in result):
        raise ValueError("Unsupported encoding")
    if len(result)>16:raise ValueError('Too many encodings')
    if "identity" in result and len(result)>1: raise ValueError("Invalid identity combination")
    return result

def encoding_header(encodings,*,supported=('gzip','br','identity')):
    from itertools import islice
    if isinstance(encodings,(str,bytes)): raise ValueError('Expected encoding inventory')
    rows=tuple(islice(encodings,17))
    if len(rows)>16 or any(not isinstance(v,str) for v in rows): raise ValueError('Invalid encodings')
    return ', '.join(content_encodings(','.join(rows),supported=supported))

def is_identity(value):
    return content_encodings(value) in ((),('identity',))

def decode_order(value,*,supported=('gzip','br','identity')):
    return tuple(v for v in reversed(content_encodings(value,supported=supported)) if v!='identity')

def require_single_encoding(value,*,supported=('gzip','br','identity')):
    rows=content_encodings(value,supported=supported)
    if len(rows)>1: raise ValueError('Multiple encodings unsupported')
    return rows[0] if rows else 'identity'

def parse_encoding_headers(values,*,supported=('gzip','br','identity')):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError('Expected header inventory')
    rows=tuple(islice(values,17))
    if len(rows)>16 or any(not isinstance(v,str) for v in rows): raise ValueError('Invalid header inventory')
    return content_encodings(','.join(rows),supported=supported)

def require_identity(value):
    if not is_identity(value): raise ValueError('Encoded content not accepted')
    return 'identity'

def encoding_report(value,*,supported=('gzip','br','identity')):
    rows=content_encodings(value,supported=supported)
    return {'encodings':rows,'compressed':any(v!='identity' for v in rows),'decode_order':tuple(v for v in reversed(rows) if v!='identity')}

def gzip_encode(data,*,maximum=1048576):
    import gzip
    if not isinstance(data,bytes) or type(maximum) is not int or not 0<=maximum<=16777216 or len(data)>maximum: raise ValueError('Invalid compression budget')
    return gzip.compress(data,mtime=0)

def gzip_decode(data,*,maximum=1048576,max_input=1048576):
    import gzip,io
    if not isinstance(data,bytes) or type(maximum) is not int or type(max_input) is not int or not 0<=maximum<=16777216 or not 0<=max_input<=16777216 or len(data)>max_input: raise ValueError('Invalid decompression budget')
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream: result=stream.read(maximum+1)
    if len(result)>maximum: raise ValueError('Decoded body exceeds budget')
    return result

def decode_body(data,encoding,*,maximum=1048576):
    if type(maximum) is not int or not 0<=maximum<=16777216 or not isinstance(data,bytes): raise ValueError('Invalid body budget')
    kind=require_single_encoding(encoding,supported=('identity','gzip'))
    if kind=='gzip': return gzip_decode(data,maximum=maximum)
    if len(data)>maximum: raise ValueError('Body exceeds budget')
    return data

def encoding_count(value,**options):
    return len(content_encodings(value,**options))

def encoding_contains(value,encoding,**options):
    return encoding in content_encodings(value,**options)

def encoding_unique(value,**options):
    rows=content_encodings(value,**options)
    if len(set(rows))!=len(rows): raise ValueError('Repeated encoding')
    return rows

def encoding_require_depth(value,maximum,**options):
    if type(maximum) is not int or not 0<=maximum<=16: raise ValueError('Invalid depth')
    rows=content_encodings(value,**options)
    if len(rows)>maximum: raise ValueError('Encoding depth exceeded')
    return rows

def encoding_from_asgi_headers(headers,**options):
    from itertools import islice
    rows=tuple(islice(headers,1001))
    if len(rows)>1000: raise ValueError('Header budget exceeded')
    values=[]
    for name,value in rows:
        if not isinstance(name,bytes) or not isinstance(value,bytes): raise ValueError('Invalid header')
        if name.lower()==b'content-encoding': values.append(value.decode('ascii'))
    return parse_encoding_headers(values,**options)

def gzip_size_report(data,*,maximum=1048576):
    encoded=gzip_encode(data,maximum=maximum)
    return {'original':len(data),'encoded':len(encoded),'saved':len(data)-len(encoded)}

def encode_body(data,encoding,*,maximum=1048576):
    kind=require_single_encoding(encoding,supported=('identity','gzip'))
    if kind=='gzip': return gzip_encode(data,maximum=maximum)
    return decode_body(data,'identity',maximum=maximum)

def decode_gzip_chain(data,encoding,*,maximum=1048576,max_layers=2):
    if type(max_layers) is not int or not 1<=max_layers<=4: raise ValueError('Invalid layer budget')
    rows=encoding_require_depth(encoding,max_layers,supported=('gzip','identity'))
    if rows in ((),('identity',)): return decode_body(data,'identity',maximum=maximum)
    for _ in rows: data=gzip_decode(data,maximum=maximum,max_input=maximum)
    return data

def decoded_digest(data,encoding,*,maximum=1048576):
    import hashlib
    return hashlib.sha256(decode_body(data,encoding,maximum=maximum)).hexdigest()

def decode_body_report(data,encoding,*,maximum=1048576):
    decoded=decode_body(data,encoding,maximum=maximum)
    return {'encoding':require_single_encoding(encoding,supported=('identity','gzip')),'encoded_bytes':len(data),'decoded_bytes':len(decoded)}
