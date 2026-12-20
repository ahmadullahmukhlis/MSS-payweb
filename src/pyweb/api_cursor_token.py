import base64,json,hmac,hashlib
class CursorCodec:
    def __init__(self,secret):
        if not isinstance(secret,bytes) or len(secret)<32: raise ValueError("Secret must contain at least 32 bytes")
        self.secret=secret
    def encode(self,position):
        if not isinstance(position,list) or len(position)>20: raise ValueError("Invalid position")
        body=json.dumps(position,separators=(",",":"),allow_nan=False).encode()
        if len(body)>2048: raise ValueError("Cursor too large")
        return base64.urlsafe_b64encode(body+hmac.digest(self.secret,body,"sha256")).decode()
    def decode(self,token):
        if not isinstance(token,str) or len(token)>4096: raise ValueError("Invalid cursor")
        try: raw=base64.b64decode(token,altchars=b"-_",validate=True)
        except ValueError as e: raise ValueError("Invalid cursor") from e
        body,signature=raw[:-32],raw[-32:]
        if len(body)>2048 or not hmac.compare_digest(signature,hmac.digest(self.secret,body,"sha256")): raise ValueError("Invalid signature")
        result=json.loads(body)
        if not isinstance(result,list) or len(result)>20: raise ValueError("Invalid position")
        return result
