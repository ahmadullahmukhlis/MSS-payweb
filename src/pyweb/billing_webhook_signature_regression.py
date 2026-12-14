import hashlib,hmac,json
def signed_fixture(event,secret,stamp):
    if not isinstance(secret,str) or not secret or type(stamp) is not int:raise ValueError("Invalid fixture configuration")
    body=json.dumps(event,separators=(",",":"),allow_nan=False).encode()
    digest=hmac.new(secret.encode(),str(stamp).encode()+b"."+body,hashlib.sha256).hexdigest()
    return body,f"t={stamp},v1={digest}"
