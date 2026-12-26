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

def accept_encoding_weights(value):
    from decimal import Decimal
    if not isinstance(value,str) or len(value)>4096:
        raise ValueError("Invalid Accept-Encoding")
    weights={}
    if not value.strip():return weights
    for item in value.split(","):
        fields=[part.strip() for part in item.split(";")]
        name=fields[0].lower()
        if not re.fullmatch(r"[a-z0-9_-]+|\*",name) or name in weights or len(fields)>2 or len(weights)>=32:
            raise ValueError("Invalid encoding preference")
        weight=Decimal(1)
        if len(fields)==2:
            match=re.fullmatch(r"q\s*=\s*(0(?:\.\d{0,3})?|1(?:\.0{0,3})?)",fields[1],re.I)
            if not match:raise ValueError("Invalid encoding weight")
            weight=Decimal(match[1])
        weights[name]=weight
    return weights


def accept_encoding_quality(weights,encoding):
    from decimal import Decimal
    if encoding in weights:return weights[encoding]
    if encoding=="identity":return Decimal(0) if weights.get("*")==0 else Decimal(1)
    return weights.get("*",Decimal(0))


def acceptable_encodings(value,*,supported=("gzip","identity")):
    from decimal import Decimal
    supported=tuple(dict.fromkeys(supported))
    if not supported or any(v not in ("gzip","identity") for v in supported):raise ValueError("Unsupported encoder")
    weights=accept_encoding_weights(value) if value is not None else None
    scores={v:(Decimal(1) if weights is None else accept_encoding_quality(weights,v)) for v in supported}
    return tuple(sorted((v for v in supported if scores[v]>0),key=lambda v:-scores[v]))


def negotiate_encoding(value,*,supported=("gzip","identity")):
    options=acceptable_encodings(value,supported=supported)
    return options[0] if options else None


def require_acceptable_encoding(value,*,supported=("gzip","identity")):
    choice=negotiate_encoding(value,supported=supported)
    if choice is None:raise ValueError("No acceptable encoding")
    return choice


def encoding_vary(value):
    if not isinstance(value,str):raise ValueError("Invalid Vary")
    names=[v.strip() for v in value.split(",") if v.strip()]
    if "*" in names:return "*"
    if not any(v.lower()=="accept-encoding" for v in names):names.append("Accept-Encoding")
    return ", ".join(names)


def negotiated_body(data,accept,*,maximum=1048576,minimum=256):
    if type(minimum) is not int or minimum<0:raise ValueError("Invalid threshold")
    data=decode_body(data,"identity",maximum=maximum)
    choice=require_acceptable_encoding(accept)
    if choice=="gzip" and len(data)<minimum and "identity" in acceptable_encodings(accept):
        choice="identity"
    return encode_body(data,choice,maximum=maximum),choice


def negotiated_headers(headers,encoding,size):
    if encoding not in ("identity","gzip") or type(size) is not int or size<0:raise ValueError("Invalid representation")
    result={k:v for k,v in headers.items() if k.lower() not in {"content-length","content-encoding","vary","etag","content-md5","digest","content-digest","repr-digest"}}
    vary=", ".join(v for k,v in headers.items() if k.lower()=="vary")
    result.update({"Content-Length":str(size),"Vary":encoding_vary(vary)})
    if encoding!="identity":result["Content-Encoding"]=encoding
    return result


def encode_negotiated_response(data,accept,headers=None,*,maximum=1048576,minimum=256):
    headers=headers or {}
    if any(k.lower() in {"content-range","content-encoding"} for k in headers):
        raise ValueError("Already encoded or partial response")
    body,kind=negotiated_body(data,accept,maximum=maximum,minimum=minimum)
    return body,negotiated_headers(headers,kind,len(body))


def negotiation_report(value):
    options=acceptable_encodings(value)
    return {"acceptable":options,"selected":options[0] if options else None}

def encoded_representation_manifest(data,encoding,*,maximum=1048576):
    import hashlib
    body=decode_body(data,encoding,maximum=maximum)
    return {'encoding':require_single_encoding(encoding,supported=('gzip','identity')),'encoded_bytes':len(data),'decoded_bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()}

def encoded_manifest_validate(manifest,*,maximum=1048576):
    if type(maximum) is not int or not 0<=maximum<=16777216 or not isinstance(manifest,dict) or set(manifest)!={'encoding','encoded_bytes','decoded_bytes','sha256'} or manifest['encoding'] not in ('gzip','identity') or any(type(manifest[k]) is not int or not 0<=manifest[k]<=16777216 for k in ('encoded_bytes','decoded_bytes')) or manifest['decoded_bytes']>maximum or not isinstance(manifest['sha256'],str) or not re.fullmatch(r'[a-f0-9]{64}',manifest['sha256']):raise ValueError('Invalid manifest')
    return dict(manifest)

def encoded_manifest_decode(data,manifest,*,maximum=1048576):
    import hashlib,hmac
    row=encoded_manifest_validate(manifest,maximum=maximum)
    if not isinstance(data,bytes) or len(data)!=row['encoded_bytes']:raise ValueError('Encoded size mismatch')
    body=decode_body(data,row['encoding'],maximum=min(maximum,row['decoded_bytes']))
    if len(body)!=row['decoded_bytes'] or not hmac.compare_digest(hashlib.sha256(body).hexdigest(),row['sha256']):raise ValueError('Decoded integrity mismatch')
    return body

def encoded_manifest_encode(body,encoding,*,maximum=1048576):
    data=encode_body(body,encoding,maximum=maximum)
    return data,encoded_representation_manifest(data,encoding,maximum=maximum)

def encoded_ratio(manifest):
    from fractions import Fraction
    row=encoded_manifest_validate(manifest,maximum=16777216)
    return Fraction(row['decoded_bytes'],row['encoded_bytes']) if row['encoded_bytes'] else None

def encoded_require_ratio(manifest,maximum):
    from math import isfinite
    if type(maximum) not in (float,int) or not isfinite(maximum) or maximum<1:raise ValueError('Invalid ratio')
    ratio=encoded_ratio(manifest)
    if ratio is not None and ratio>maximum:raise ValueError('Expansion ratio exceeded')
    return manifest

def encoded_ratio_decode(data,manifest,*,maximum_ratio,maximum=1048576):
    encoded_require_ratio(manifest,maximum_ratio)
    return encoded_manifest_decode(data,manifest,maximum=maximum)

def encoded_manifest_headers(manifest):
    row=encoded_manifest_validate(manifest,maximum=16777216)
    return negotiated_headers({},row['encoding'],row['encoded_bytes'])

def encoded_negotiated_manifest(data,accept,*,maximum=1048576,minimum=256):
    body,encoding=negotiated_body(data,accept,maximum=maximum,minimum=minimum)
    return body,encoded_representation_manifest(body,encoding,maximum=maximum)

def encoded_manifest_reencode(data,manifest,encoding,*,maximum=1048576):
    body=encoded_manifest_decode(data,manifest,maximum=maximum)
    return encoded_manifest_encode(body,encoding,maximum=maximum)


def gzip_stream_limits(maximum,max_input,chunk_limit):
    if any(type(v) is not int for v in (maximum,max_input,chunk_limit)) or not 0<=maximum<=16777216 or not 0<=max_input<=16777216 or not 1<=chunk_limit<=100000:raise ValueError("Invalid stream limits")
    return maximum,max_input,chunk_limit

def gzip_stream_decode(chunks,*,maximum=1048576,max_input=1048576,chunk_limit=10000):
    import zlib
    gzip_stream_limits(maximum,max_input,chunk_limit)
    decoder=zlib.decompressobj(16+zlib.MAX_WBITS);total=0;output=bytearray()
    for i,chunk in enumerate(chunks):
        if i>=chunk_limit or not isinstance(chunk,bytes):raise ValueError("Invalid compressed chunk")
        total+=len(chunk)
        if total>max_input:raise ValueError("Compressed budget exceeded")
        output.extend(decoder.decompress(chunk,maximum-len(output)+1))
        if len(output)>maximum or decoder.unconsumed_tail or decoder.unused_data:raise ValueError("Decoded budget or framing rejected")
    if not decoder.eof:raise ValueError("Incomplete gzip stream")
    return bytes(output)

def identity_stream_decode(chunks,*,maximum=1048576,chunk_limit=10000):
    gzip_stream_limits(maximum,maximum,chunk_limit);output=bytearray()
    for i,chunk in enumerate(chunks):
        if i>=chunk_limit or not isinstance(chunk,bytes) or len(output)+len(chunk)>maximum:raise ValueError("Body budget exceeded")
        output.extend(chunk)
    return bytes(output)

def encoded_stream_body(chunks,encoding,**limits):
    kind=require_single_encoding(encoding,supported=("gzip","identity"))
    if kind=="gzip":return gzip_stream_decode(chunks,**limits)
    maximum=min(limits.get("maximum",1048576),limits.get("max_input",1048576))
    return identity_stream_decode(chunks,maximum=maximum,chunk_limit=limits.get("chunk_limit",10000))

def stream_digest(chunks,encoding,**limits):
    import hashlib
    return hashlib.sha256(encoded_stream_body(chunks,encoding,**limits)).hexdigest()

def stream_verify_digest(chunks,encoding,expected,**limits):
    import hashlib,hmac
    if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected):raise ValueError("Invalid digest")
    data=encoded_stream_body(chunks,encoding,**limits)
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(),expected):raise ValueError("Digest mismatch")
    return data

def stream_decode_json(chunks,encoding,**limits):
    import json
    return json.loads(encoded_stream_body(chunks,encoding,**limits).decode("utf-8"))

def stream_encoding_from_request(request):
    values=request.headers.getlist("content-encoding")
    rows=parse_encoding_headers(values,supported=("gzip","identity"))
    return require_single_encoding(",".join(rows),supported=("gzip","identity"))

def stream_decode_request(request,*,maximum=1048576,max_input=1048576,chunk_limit=10000):
    from fastapi import HTTPException
    gzip_stream_limits(maximum,max_input,chunk_limit)
    async def read():
        chunks=[];size=0
        try:
            kind=stream_encoding_from_request(request)
            async for chunk in request.stream():
                size+=len(chunk)
                if len(chunks)>=chunk_limit or size>max_input:raise HTTPException(413,"Body exceeds budget")
                chunks.append(chunk)
            return encoded_stream_body(chunks,kind,maximum=maximum,max_input=max_input,chunk_limit=chunk_limit)
        except (ValueError,UnicodeError) as exc:raise HTTPException(400,"Invalid encoded body") from exc
    return read()

def stream_body_dependency(*,maximum=1048576,max_input=1048576,chunk_limit=10000):
    from fastapi import Request
    gzip_stream_limits(maximum,max_input,chunk_limit)
    async def dependency(request:Request):
        return await stream_decode_request(request,maximum=maximum,max_input=max_input,chunk_limit=chunk_limit)
    return dependency


def stream_decode_json_strict(chunks,encoding,*,maximum=1048576,max_input=1048576,
                              chunk_limit=10000,max_depth=64,max_nodes=100000):
    """Validate JSON structure after bounded content decoding."""
    from .http_json_body_strict import decode_strict_json,validate_json_limit,validate_json_complexity
    validate_json_limit(maximum)
    validate_json_complexity(max_depth,max_nodes)
    data=encoded_stream_body(chunks,encoding,maximum=maximum,max_input=max_input,chunk_limit=chunk_limit)
    return decode_strict_json(data,max_bytes=maximum,max_depth=max_depth,max_nodes=max_nodes)
