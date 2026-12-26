def content_length(values, *, maximum=10485760):
    if type(maximum) is not int or maximum<0: raise ValueError("Invalid maximum")
    from itertools import islice
    if isinstance(values,(str,bytes)):raise ValueError('Expected header inventory')
    values=list(islice(values,2))
    if not values: return None
    if len(values)!=1: raise ValueError("Ambiguous content length")
    value=values[0]
    if not isinstance(value,str) or not value.isascii() or not value.isdecimal() or len(value)>20:
        raise ValueError("Invalid content length")
    number=int(value)
    if number>maximum: raise ValueError("Content too large")
    return number

def require_content_length(values,*,maximum=10485760):
    result=content_length(values,maximum=maximum)
    if result is None: raise ValueError('Content-Length required')
    return result

def content_length_header(size,*,maximum=10485760):
    if type(size) is not int or size<0: raise ValueError('Invalid content size')
    return str(content_length([str(size)],maximum=maximum))

def body_length_matches(values,body,*,maximum=10485760):
    if not isinstance(body,bytes): raise TypeError('Expected body bytes')
    return require_content_length(values,maximum=maximum)==len(body)

def require_body_length(values,body,**options):
    if not body_length_matches(values,body,**options): raise ValueError('Body size mismatch')
    return body

def validate_framing(length_values,transfer_values,*,maximum=10485760):
    from itertools import islice
    if isinstance(transfer_values,(str,bytes)): raise ValueError('Expected transfer header inventory')
    transfer=tuple(islice(transfer_values,2));length=content_length(length_values,maximum=maximum)
    if transfer and (len(transfer)!=1 or not isinstance(transfer[0],str) or transfer[0].strip().lower()!='chunked' or length is not None): raise ValueError('Ambiguous or unsupported framing')
    return {'length':length,'chunked':bool(transfer)}

def declared_length(headers,*,maximum=10485760):
    from itertools import islice
    rows=tuple(islice(headers,1001))
    if len(rows)>1000: raise ValueError('Header budget exceeded')
    values=[]
    for name,value in rows:
        if not isinstance(name,bytes) or not isinstance(value,bytes): raise ValueError('Expected ASGI headers')
        if name.lower()==b'content-length': values.append(value.decode('ascii'))
    return content_length(values,maximum=maximum)

def body_size_header(body,*,maximum=10485760):
    if not isinstance(body,bytes): raise TypeError('Expected bytes')
    return content_length_header(len(body),maximum=maximum)

def length_remaining(declared,received):
    if type(declared) is not int or type(received) is not int or not 0<=received<=declared: raise ValueError('Invalid byte progress')
    return declared-received

def verify_body_chunks(chunks,*,declared,maximum=10485760,max_chunks=100000):
    require_content_length([content_length_header(declared,maximum=maximum)],maximum=maximum)
    if type(max_chunks) is not int or not 1<=max_chunks<=1000000: raise ValueError('Invalid chunk budget')
    received=0
    for index,chunk in enumerate(chunks):
        if index>=max_chunks or not isinstance(chunk,bytes): raise ValueError('Invalid chunk')
        received+=len(chunk);length_remaining(declared,received)
        yield chunk
    if received!=declared: raise ValueError('Truncated body')

def collect_body(chunks,*,declared,maximum=10485760):
    return b''.join(verify_body_chunks(chunks,declared=declared,maximum=maximum))

def framing_from_scope(scope,*,maximum=10485760):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000: raise ValueError("Header budget exceeded")
    lengths,transfers=[],[]
    for name,value in rows:
        if not isinstance(name,bytes) or not isinstance(value,bytes): raise ValueError("Expected ASGI headers")
        if name.lower()==b"content-length": lengths.append(value.decode("ascii"))
        if name.lower()==b"transfer-encoding": transfers.append(value.decode("ascii"))
    return validate_framing(lengths,transfers,maximum=maximum)

def body_budget(body,*,maximum=10485760):
    if not isinstance(body,bytes) or type(maximum) is not int or maximum<0 or len(body)>maximum: raise ValueError("Invalid body budget")
    return len(body)

def framing_body(scope,body,*,maximum=10485760):
    framing=framing_from_scope(scope,maximum=maximum)
    size=body_budget(body,maximum=maximum)
    if framing["length"] is not None and framing["length"]!=size: raise ValueError("Body length mismatch")
    return body

def framing_headers(size,*,maximum=10485760):
    return {"Content-Length":content_length_header(size,maximum=maximum)}

def apply_body_length(response,body,*,maximum=10485760):
    size=body_budget(body,maximum=maximum)
    if getattr(response,"body",None)!=body: raise ValueError("Response body mismatch")
    if "Transfer-Encoding" in response.headers: raise ValueError("Conflicting transfer encoding")
    response.headers["Content-Length"]=content_length_header(size,maximum=maximum)
    return response

def body_progress(declared,received):
    remaining=length_remaining(declared,received)
    return {"declared":declared,"received":received,"remaining":remaining,"complete":remaining==0}

async def collect_asgi_body(receive,*,maximum=10485760,max_chunks=100000):
    if type(maximum) is not int or maximum<0 or type(max_chunks) is not int or not 1<=max_chunks<=1000000: raise ValueError("Invalid body policy")
    result=bytearray()
    for _ in range(max_chunks):
        message=await receive()
        if message.get("type")!="http.request": raise ValueError("Incomplete HTTP body")
        data=message.get("body",b"")
        more=message.get("more_body",False)
        if not isinstance(data,bytes) or type(more) is not bool or len(result)+len(data)>maximum: raise ValueError("Invalid body chunk")
        result.extend(data)
        if not more: return bytes(result)
    raise ValueError("Too many body chunks")

async def collect_framed_body(scope,receive,*,maximum=10485760,max_chunks=100000):
    framing=framing_from_scope(scope,maximum=maximum)
    body=await collect_asgi_body(receive,maximum=framing["length"] if framing["length"] is not None else maximum,max_chunks=max_chunks)
    if framing["length"] is not None and len(body)!=framing["length"]: raise ValueError("Body length mismatch")
    return body

def require_empty_body(scope,body,*,maximum=10485760):
    from collections.abc import Mapping
    if not isinstance(scope,Mapping):
        scope={'headers':scope}
    if framing_body(scope,body,maximum=maximum): raise ValueError("Expected empty body")
    return body

def framing_report(scope,body,*,maximum=10485760):
    framing=framing_from_scope(scope,maximum=maximum)
    size=body_budget(body,maximum=maximum)
    return {**framing,"received":size,"matches":framing["length"] is None or framing["length"]==size}

def framing_mode(length_values,transfer_values,*,maximum=10485760):
    row=validate_framing(length_values,transfer_values,maximum=maximum)
    return 'chunked' if row['chunked'] else 'fixed' if row['length'] is not None else 'unspecified'

def framing_from_headers(headers,*,maximum=10485760):
    from itertools import islice
    rows=tuple(islice(headers,1001))
    if len(rows)>1000: raise ValueError('Header budget exceeded')
    length=[];transfer=[]
    for name,value in rows:
        if not isinstance(name,bytes) or not isinstance(value,bytes): raise ValueError('Expected ASGI headers')
        if name.lower()==b'content-length': length.append(value.decode('ascii'))
        if name.lower()==b'transfer-encoding': transfer.append(value.decode('ascii'))
    return validate_framing(length,transfer,maximum=maximum)

def require_fixed_framing(headers,*,maximum=10485760):
    row=framing_from_headers(headers,maximum=maximum)
    if row['length'] is None: raise ValueError('Fixed framing required')
    return row['length']

def length_progress(declared,received):
    remaining=length_remaining(declared,received)
    return {'received':received,'remaining':remaining,'complete':remaining==0}

def length_fraction(declared,received):
    from fractions import Fraction
    length_remaining(declared,received)
    return Fraction(received,declared) if declared else Fraction(1)

def body_framing_report(headers,body,*,maximum=10485760):
    if not isinstance(body,bytes) or len(body)>maximum: raise ValueError('Invalid body')
    row=framing_from_headers(headers,maximum=maximum)
    return {**row,'received':len(body),'matches':None if row['length'] is None else row['length']==len(body)}

def verified_chunk_manifest(chunks,*,declared,maximum=10485760):
    import hashlib
    h=hashlib.sha256();count=0
    for chunk in verify_body_chunks(chunks,declared=declared,maximum=maximum): h.update(chunk);count+=1
    return {'length':declared,'chunks':count,'sha256':h.hexdigest()}

def verify_body_headers(headers,chunks,*,maximum=10485760):
    declared=require_fixed_framing(headers,maximum=maximum)
    return verify_body_chunks(chunks,declared=declared,maximum=maximum)

def collect_body_headers(headers,chunks,*,maximum=10485760):
    return b''.join(verify_body_headers(headers,chunks,maximum=maximum))

def body_manifest_validate(manifest,*,maximum=10485760):
    import re
    if not isinstance(manifest,dict) or set(manifest)!={'length','chunks','sha256'} or type(manifest['chunks']) is not int or not 0<=manifest['chunks']<=1000000 or not isinstance(manifest['sha256'],str) or not re.fullmatch(r'[a-f0-9]{64}',manifest['sha256']):raise ValueError('Invalid manifest')
    content_length_header(manifest['length'],maximum=maximum)
    return dict(manifest)

def body_manifest_verify(chunks,manifest,*,maximum=10485760):
    import hmac
    expected=body_manifest_validate(manifest,maximum=maximum)
    actual=verified_chunk_manifest(chunks,declared=expected['length'],maximum=maximum)
    if actual['chunks']!=expected['chunks'] or not hmac.compare_digest(actual['sha256'],expected['sha256']):raise ValueError('Body integrity mismatch')
    return actual

def body_manifest_collect(chunks,manifest,*,maximum=10485760):
    import hashlib,hmac
    row=body_manifest_validate(manifest,maximum=maximum);parts=[];count=0
    for chunk in verify_body_chunks(chunks,declared=row['length'],maximum=maximum):
        parts.append(chunk);count+=1
    body=b''.join(parts)
    if count!=row['chunks'] or not hmac.compare_digest(hashlib.sha256(body).hexdigest(),row['sha256']):raise ValueError('Body integrity mismatch')
    return body

def framed_manifest(headers,chunks,*,maximum=10485760):
    length=require_fixed_framing(headers,maximum=maximum)
    return verified_chunk_manifest(chunks,declared=length,maximum=maximum)

def framed_manifest_require(headers,chunks,manifest,*,maximum=10485760):
    row=body_manifest_validate(manifest,maximum=maximum)
    if require_fixed_framing(headers,maximum=maximum)!=row['length']:raise ValueError('Length mismatch')
    return body_manifest_verify(chunks,row,maximum=maximum)

def body_sha256(body,*,maximum=10485760):
    import hashlib
    body_budget(body,maximum=maximum)
    return hashlib.sha256(body).hexdigest()

def body_require_digest(body,digest,*,maximum=10485760):
    import hmac,re
    if not isinstance(digest,str) or not re.fullmatch(r'[a-f0-9]{64}',digest) or not hmac.compare_digest(body_sha256(body,maximum=maximum),digest):raise ValueError('Body integrity mismatch')
    return body

def framed_body_require_digest(scope,body,digest,*,maximum=10485760):
    framing_body(scope,body,maximum=maximum)
    return body_require_digest(body,digest,maximum=maximum)

def body_manifest_report(body,*,maximum=10485760):
    return {'length':body_budget(body,maximum=maximum),'sha256':body_sha256(body,maximum=maximum)}

async def collect_framed_verified_body(scope,receive,digest,*,maximum=10485760,max_chunks=100000):
    body=await collect_framed_body(scope,receive,maximum=maximum,max_chunks=max_chunks)
    return body_require_digest(body,digest,maximum=maximum)
