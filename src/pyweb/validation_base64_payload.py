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
