import base64,json,hmac,hashlib
class CursorCodec:
    def __init__(self,secret,*,context=None):
        if not isinstance(secret,bytes) or len(secret)<32: raise ValueError("Secret must contain at least 32 bytes")
        if context is not None and (not isinstance(context,str) or not context or len(context)>256):raise ValueError('Invalid cursor context')
        self.secret=secret if context is None else hmac.digest(secret,b'pyweb:cursor:'+context.encode('utf-8'),'sha256')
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
        def reject_constant(value):raise ValueError('Invalid cursor constant')
        result=json.loads(body,parse_constant=reject_constant)
        if not isinstance(result,list) or len(result)>20: raise ValueError("Invalid position")
        return result

    def encode_named(self,position,fields):
        fields=_cursor_fields(fields)
        if not isinstance(position,dict) or set(position)!=set(fields): raise ValueError("Cursor field mismatch")
        return self.encode([position[f] for f in fields])

    def decode_named(self,token,fields):
        fields=_cursor_fields(fields)
        values=self.decode(token)
        if len(values)!=len(fields): raise ValueError("Cursor field mismatch")
        return dict(zip(fields,values))

    def encode_record(self,record,fields):
        fields=_cursor_fields(fields)
        if not isinstance(record,dict) or any(f not in record for f in fields): raise ValueError("Missing cursor fields")
        return self.encode_named({f:record[f] for f in fields},fields)

    def decode_length(self,token,length):
        if type(length) is not int or not 1<=length<=20: raise ValueError("Invalid cursor length")
        values=self.decode(token)
        if len(values)!=length: raise ValueError("Cursor length mismatch")
        return values

    def valid(self,token):
        try: self.decode(token)
        except (ValueError,UnicodeError,RecursionError): return False
        return True

def _cursor_fields(fields):
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=20 or any(not isinstance(f,str) or not f or len(f)>128 for f in fields) or len(set(fields))!=len(fields): raise ValueError("Invalid cursor fields")
    return tuple(fields)

def cursor_position(record,fields):
    fields=_cursor_fields(fields)
    if not isinstance(record,dict) or any(f not in record for f in fields): raise ValueError("Missing cursor field")
    return tuple(record[f] for f in fields)

def cursor_after(record,position,fields,*,descending=False):
    if type(descending) is not bool: raise ValueError("Invalid sort direction")
    key=cursor_position(record,fields)
    if not isinstance(position,(list,tuple)) or len(position)!=len(key): raise ValueError("Cursor length mismatch")
    return key<tuple(position) if descending else key>tuple(position)

def cursor_page(records,fields,*,limit=20,descending=False):
    from itertools import islice
    fields=_cursor_fields(fields)
    if type(limit) is not int or not 1<=limit<=1000 or type(descending) is not bool: raise ValueError("Invalid page policy")
    rows=tuple(islice(records,limit+1))
    keys=tuple(cursor_position(r,fields) for r in rows)
    if any(not (a>b if descending else a<b) for a,b in zip(keys,keys[1:])): raise ValueError("Cursor records must be strictly ordered")
    return {"data":list(rows[:limit]),"has_more":len(rows)>limit}

def cursor_next_token(codec,page,fields):
    if not isinstance(codec,CursorCodec) or not isinstance(page,dict) or type(page.get("has_more")) is not bool or not isinstance(page.get("data"),list): raise ValueError("Invalid cursor page")
    if not page["has_more"]: return None
    if not page["data"]: raise ValueError("Empty continuation")
    return codec.encode_record(page["data"][-1],fields)

def cursor_page_response(codec,records,fields,*,limit=20,descending=False):
    page=cursor_page(records,fields,limit=limit,descending=descending)
    return {**page,"next_cursor":cursor_next_token(codec,page,fields)}
