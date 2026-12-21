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

def require_empty_body(headers,body,*,maximum=10485760):
    row=body_framing_report(headers,body,maximum=maximum)
    if row['received'] or row['length'] not in (None,0): raise ValueError('Expected empty body')
    return body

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
