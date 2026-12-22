import base64
import binascii

def decode_payload(value, *, maximum=65536, urlsafe=False):
    if type(maximum) is not int or maximum<0: raise ValueError("Invalid limit")
    if not isinstance(value,str) or not value.isascii() or len(value)>4*((maximum+2)//3):
        raise ValueError("Invalid encoded payload")
    try:
        result=base64.b64decode(value,altchars=b"-_" if urlsafe else None,validate=True)
    except (ValueError,binascii.Error) as e:
        raise ValueError("Invalid encoded payload") from e
    canonical=(base64.urlsafe_b64encode(result) if urlsafe else base64.b64encode(result)).decode("ascii")
    if len(result)>maximum or canonical!=value: raise ValueError("Invalid encoded payload")
    return result

def encode_payload(data,*,maximum=65536,urlsafe=False):
    if type(maximum) is not int or maximum<0 or type(urlsafe) is not bool or not isinstance(data,bytes) or len(data)>maximum: raise ValueError('Invalid payload')
    return (base64.urlsafe_b64encode(data) if urlsafe else base64.b64encode(data)).decode('ascii')

def valid_payload(value,**options):
    try: decode_payload(value,**options)
    except (ValueError,TypeError): return False
    return True

def payload_size(value,**options):
    return len(decode_payload(value,**options))

def payload_digest(value,**options):
    import hashlib
    return hashlib.sha256(decode_payload(value,**options)).hexdigest()

def verify_payload(value,digest,**options):
    import hmac,re
    if not isinstance(digest,str) or not re.fullmatch(r'[a-f0-9]{64}',digest): raise ValueError('Invalid digest')
    return hmac.compare_digest(payload_digest(value,**options),digest)

def decode_text(value,**options):
    return decode_payload(value,**options).decode('utf-8',errors='strict')

def encode_text(value,**options):
    if not isinstance(value,str): raise TypeError('Expected text')
    return encode_payload(value.encode('utf-8'),**options)

def transcode_payload(value,*,source_urlsafe=False,target_urlsafe=True,maximum=65536):
    if type(source_urlsafe) is not bool or type(target_urlsafe) is not bool: raise ValueError('Invalid encoding policy')
    return encode_payload(decode_payload(value,maximum=maximum,urlsafe=source_urlsafe),maximum=maximum,urlsafe=target_urlsafe)

def decode_batch(values,*,maximum=65536,max_total=1048576,urlsafe=False):
    if not isinstance(values,(list,tuple)) or len(values)>100 or type(max_total) is not int or not 0<=max_total<=16777216: raise ValueError('Invalid batch')
    result=[];total=0
    for v in values:
        raw=decode_payload(v,maximum=maximum,urlsafe=urlsafe);total+=len(raw)
        if total>max_total: raise ValueError('Batch exceeds budget')
        result.append(raw)
    return tuple(result)

def require_payload_size(value,*,minimum=0,maximum=65536,urlsafe=False):
    if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum: raise ValueError('Invalid size')
    raw=decode_payload(value,maximum=maximum,urlsafe=urlsafe)
    if len(raw)<minimum: raise ValueError('Payload too small')
    return raw


def encode_unpadded(data,*,maximum=65536):
    return encode_payload(data,maximum=maximum,urlsafe=True).rstrip('=')


def decode_unpadded(value,*,maximum=65536):
    import re
    if type(maximum) is not int or not 0<=maximum<=16777216 or not isinstance(value,str) or len(value)>4*((maximum+2)//3) or not re.fullmatch(r'[A-Za-z0-9_-]*',value): raise ValueError('Invalid payload')
    raw=decode_payload(value+'='*((-len(value))%4),maximum=maximum,urlsafe=True)
    if encode_unpadded(raw,maximum=maximum)!=value: raise ValueError('Noncanonical payload')
    return raw


def unpadded_valid(value,**limits):
    try: decode_unpadded(value,**limits)
    except (ValueError,TypeError): return False
    return True


def unpadded_text(value,**limits):
    return decode_unpadded(value,**limits).decode('utf-8')


def unpadded_digest(value,**limits):
    import hashlib
    return hashlib.sha256(decode_unpadded(value,**limits)).hexdigest()


def unpadded_require_digest(value,digest,**limits):
    import hmac,re
    if not isinstance(digest,str) or not re.fullmatch(r'[0-9a-f]{64}',digest): raise ValueError('Invalid digest')
    raw=decode_unpadded(value,**limits)
    import hashlib
    if not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),digest): raise ValueError('Integrity mismatch')
    return raw


def unpadded_batch(values,*,maximum=65536,max_total=1048576):
    if not isinstance(values,(list,tuple)) or len(values)>100 or type(max_total) is not int or not 0<=max_total<=16777216: raise ValueError('Invalid batch')
    result=[];total=0
    for value in values:
        row=decode_unpadded(value,maximum=min(maximum,max_total-total));total+=len(row);result.append(row)
    return tuple(result)


def unpadded_to_standard(value,*,maximum=65536):
    return encode_payload(decode_unpadded(value,maximum=maximum),maximum=maximum)


def standard_to_unpadded(value,*,maximum=65536):
    return encode_unpadded(decode_payload(value,maximum=maximum),maximum=maximum)


def unpadded_json(value,*,maximum=65536):
    import json,math
    def pairs(items):
        row={}
        for k,v in items:
            if k in row: raise ValueError('Duplicate key')
            row[k]=v
        return row
    def reject(v): raise ValueError('Invalid number')
    def finite(v):
        n=float(v)
        if not math.isfinite(n): raise ValueError('Invalid number')
        return n
    return json.loads(unpadded_text(value,maximum=maximum),object_pairs_hook=pairs,parse_constant=reject,parse_float=finite)

def payload_manifest(value,**options):
    import hashlib
    raw=decode_payload(value,**options)
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def payload_validate_manifest(manifest,*,maximum=65536):
    import re
    if type(maximum) is not int or not 0<=maximum<=16777216 or not isinstance(manifest,dict) or set(manifest)!={'bytes','sha256'} or type(manifest['bytes']) is not int or not 0<=manifest['bytes']<=maximum or not isinstance(manifest['sha256'],str) or not re.fullmatch(r'[a-f0-9]{64}',manifest['sha256']): raise ValueError('Invalid manifest')
    return dict(manifest)

def payload_require_manifest(value,manifest,*,maximum=65536,urlsafe=False):
    import hashlib,hmac
    row=payload_validate_manifest(manifest,maximum=maximum);raw=decode_payload(value,maximum=row['bytes'],urlsafe=urlsafe)
    if len(raw)!=row['bytes'] or not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),row['sha256']): raise ValueError('Payload integrity mismatch')
    return raw

def payload_encode_document(data,*,maximum=65536,urlsafe=False):
    value=encode_payload(data,maximum=maximum,urlsafe=urlsafe)
    return {'value':value,'manifest':payload_manifest(value,maximum=maximum,urlsafe=urlsafe),'urlsafe':urlsafe}

def payload_decode_document(document,*,maximum=65536):
    if not isinstance(document,dict) or set(document)!={'value','manifest','urlsafe'} or type(document['urlsafe']) is not bool: raise ValueError('Invalid payload document')
    return payload_require_manifest(document['value'],document['manifest'],maximum=maximum,urlsafe=document['urlsafe'])

def payload_document_batch(documents,*,maximum=65536,max_total=1048576):
    if not isinstance(documents,(tuple,list)) or len(documents)>100 or type(max_total) is not int or not 0<=max_total<=16777216: raise ValueError('Invalid batch')
    rows=[];total=0
    for v in documents:
        raw=payload_decode_document(v,maximum=min(maximum,max_total-total));total+=len(raw);rows.append(raw)
    return tuple(rows)

def payload_document_text(document,**options):
    return payload_decode_document(document,**options).decode('utf-8')

def payload_document_json(document,**options):
    from .http_json_body_strict import decode_strict_json
    return decode_strict_json(payload_decode_document(document,**options),max_bytes=max(1,options.get('maximum',65536)))

def payload_document_report(documents,**options):
    rows=payload_document_batch(documents,**options)
    return {'count':len(rows),'bytes':sum(map(len,rows))}

def payload_document_transcode(document,*,urlsafe,maximum=65536):
    return payload_encode_document(payload_decode_document(document,maximum=maximum),maximum=maximum,urlsafe=urlsafe)
