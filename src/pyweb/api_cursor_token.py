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

class ExpiringCursorCodec:
    """Signed pagination state; tokens are not encrypted and must not hold secrets."""
    def __init__(self,keys,*,active,context,clock=None,max_ttl=3600):
        from time import time
        if not isinstance(keys,dict) or not 1<=len(keys)<=8 or active not in keys or any(not isinstance(k,str) or not k.isascii() or not k.isalnum() or len(k)>32 for k in keys):raise ValueError("Invalid cursor key ring")
        if not isinstance(context,str) or not context or len(context)>256 or type(max_ttl) is not int or not 1<=max_ttl<=86400:raise ValueError("Invalid cursor policy")
        self._keys={k:CursorCodec(v,context="expiring:"+context+":"+k) for k,v in keys.items()}
        self.active,self.max_ttl,self.clock=active,max_ttl,clock or time

    def now(self):
        import math
        value=self.clock()
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<2**53:raise ValueError("Invalid clock")
        return int(value)

    def encode(self,position,*,ttl=300):
        if not isinstance(position,list) or len(position)>20 or type(ttl) is not int or not 1<=ttl<=self.max_ttl:raise ValueError("Invalid cursor position or TTL")
        now=self.now()
        return self.active+"."+self._keys[self.active].encode([now,now+ttl,position])

    def inspect(self,token):
        if not isinstance(token,str) or len(token)>4130 or token.count(".")!=1:raise ValueError("Invalid cursor")
        key,encoded=token.split(".",1)
        if key not in self._keys:raise ValueError("Unknown cursor key")
        values=self._keys[key].decode(encoded)
        if len(values)!=3:raise ValueError("Invalid cursor envelope")
        issued,expires,position=values
        if type(issued) is not int or type(expires) is not int or not 0<=issued<expires<=issued+self.max_ttl or not isinstance(position,list) or len(position)>20:raise ValueError("Invalid cursor envelope")
        now=self.now()
        if not issued<=now<expires:raise ValueError("Cursor expired or not yet valid")
        return {"key":key,"issued":issued,"expires":expires,"position":position}

    def decode(self,token):
        return self.inspect(token)["position"]

    def remaining(self,token):
        result=self.inspect(token)
        return max(0,result["expires"]-self.now())

    def valid(self,token):
        try:self.decode(token)
        except (ValueError,UnicodeError,RecursionError):return False
        return True

    def encode_named(self,position,fields,*,ttl=300):
        fields=_cursor_fields(fields)
        if not isinstance(position,dict) or position.keys()!=set(fields):raise ValueError("Cursor field mismatch")
        return self.encode([position[k] for k in fields],ttl=ttl)

    def decode_named(self,token,fields):
        fields=_cursor_fields(fields);position=self.decode(token)
        if len(fields)!=len(position):raise ValueError("Cursor field mismatch")
        return dict(zip(fields,position))

    def reissue(self,token):
        info=self.inspect(token)
        if info["key"]==self.active:return token
        return self.active+"."+self._keys[self.active].encode([info["issued"],info["expires"],info["position"]])

    def page(self,records,fields,*,limit=20,descending=False,ttl=300):
        page=cursor_page(records,fields,limit=limit,descending=descending)
        page["next_cursor"]=self.encode(list(cursor_position(page["data"][-1],fields)),ttl=ttl) if page["has_more"] else None
        return page

def cursor_timed_contract(fields,types,*,ttl=300):
    fields=_cursor_fields(fields)
    if not isinstance(types,dict) or set(types)!=set(fields) or any(v not in (str,int,float,bool) for v in types.values()) or type(ttl) is not int or not 1<=ttl<=86400:raise ValueError("Invalid cursor contract")
    return {"fields":fields,"types":dict(types),"ttl":ttl}

def cursor_timed_position(position,contract):
    contract=cursor_timed_contract(**contract)
    if not isinstance(position,dict) or position.keys()!=contract["types"].keys() or any(type(position[k]) is not v for k,v in contract["types"].items()):raise ValueError("Cursor type mismatch")
    return [position[k] for k in contract["fields"]]

def cursor_query_digest(query):
    raw=json.dumps(query,sort_keys=True,allow_nan=False,separators=(",",":")).encode()
    if len(raw)>65536:raise ValueError("Query exceeds budget")
    return hashlib.sha256(raw).hexdigest()

def cursor_timed_codec(secret,context,query,contract):
    contract=cursor_timed_contract(**contract)
    if not isinstance(context,str) or not context or len(context)>128:raise ValueError("Invalid context")
    digest=cursor_query_digest([context,query,list(contract["fields"]),[contract["types"][k].__name__ for k in contract["fields"]],contract["ttl"]])
    return CursorCodec(secret,context=digest)

def cursor_timed_encode(codec,position,contract,now):
    if type(now) is not int or now<0:raise ValueError("Invalid clock")
    values=cursor_timed_position(position,contract)
    return codec.encode([now,values])

def cursor_timed_decode(codec,token,contract,now):
    contract=cursor_timed_contract(**contract)
    if type(now) is not int or now<0:raise ValueError("Invalid clock")
    issued,values=codec.decode_length(token,2)
    if type(issued) is not int or not 0<=issued<=now<issued+contract["ttl"] or not isinstance(values,list) or len(values)!=len(contract["fields"]):raise ValueError("Invalid or expired cursor")
    row=dict(zip(contract["fields"],values));cursor_timed_position(row,contract)
    return row

def cursor_timed_page(codec,records,contract,now,*,limit=20,descending=False):
    contract=cursor_timed_contract(**contract)
    page=cursor_page(records,contract["fields"],limit=limit,descending=descending)
    for row in page["data"]:cursor_timed_position({k:row[k] for k in contract["fields"]},contract)
    token=cursor_timed_encode(codec,{k:page["data"][-1][k] for k in contract["fields"]},contract,now) if page["has_more"] else None
    return {**page,"next_cursor":token}

def cursor_timed_resume(codec,token,contract,now,records,*,limit=20,descending=False):
    position=cursor_timed_decode(codec,token,contract,now)
    fields=contract["fields"]
    return cursor_timed_page(codec,(r for r in records if cursor_after(r,cursor_position(position,fields),fields,descending=descending)),contract,now,limit=limit,descending=descending)

def cursor_timed_valid(codec,token,contract,now):
    try:cursor_timed_decode(codec,token,contract,now)
    except (ValueError,TypeError,UnicodeError):return False
    return True

def cursor_timed_dependency(secret,context,query,contract,clock):
    from fastapi import Request,HTTPException
    codec=cursor_timed_codec(secret,context,query,contract)
    def dependency(request:Request):
        rows=request.query_params.getlist("cursor")
        if not rows:return None
        try:
            if len(rows)!=1:raise ValueError("Ambiguous cursor")
            return cursor_timed_decode(codec,rows[0],contract,clock())
        except ValueError:raise HTTPException(400,"Invalid cursor") from None
    return dependency
