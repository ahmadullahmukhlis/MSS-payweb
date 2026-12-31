"""Application secrets, signed values and server-side browser sessions."""
import base64, hashlib, hmac, json, secrets, time, re
from cryptography.fernet import Fernet, MultiFernet
from sqlalchemy import String, Integer, ForeignKey, delete, select, func
from sqlalchemy.orm import Mapped, mapped_column
from fastapi import HTTPException, Request, Response
from .database import Model

class Encryption:
    def __init__(self,keys):
        if not isinstance(keys,(list,tuple)) or not 1<=len(keys)<=100:
            raise ValueError("Invalid encryption key ring")
        if any(not isinstance(k,(str,bytes)) for k in keys):
            raise ValueError("Invalid encryption key type")
        self.engine=MultiFernet([Fernet(k.encode() if isinstance(k,str) else k) for k in keys])
    @staticmethod
    def key(): return Fernet.generate_key().decode()
    def encrypt(self,data):
        if not isinstance(data,bytes):
            raise TypeError("Expected plaintext bytes")
        return self.engine.encrypt(data).decode()
    def decrypt(self,token,ttl=None):
        if not isinstance(token,str):
            raise TypeError("Expected encrypted token text")
        if ttl is not None and (type(ttl) is not int or ttl<0):
            raise ValueError("Invalid encryption lifetime")
        return self.engine.decrypt(token.encode(),ttl=ttl)
    def rotate(self,token):
        if not isinstance(token,str):
            raise TypeError("Expected encrypted token text")
        return self.engine.rotate(token.encode()).decode()

    def is_valid(self,token,ttl=None):
        """Check authentication and optional age without exposing plaintext."""
        from cryptography.fernet import InvalidToken
        if not isinstance(token,str):return False
        try:self.decrypt(token,ttl=ttl)
        except (InvalidToken,ValueError,TypeError):return False
        return True

    def encrypt_text(self,value):
        """Encrypt a Unicode string encoded as UTF-8."""
        if not isinstance(value,str):raise TypeError("Expected text")
        return self.encrypt(value.encode("utf-8"))

    def decrypt_text(self,token,ttl=None):
        """Decrypt text with the configured key ring and optional lifetime."""
        return self.decrypt(token,ttl=ttl).decode("utf-8",errors="strict")

    def encrypt_json(self,value):
        """Encrypt JSON-compatible application data using the configured key ring."""
        return self.encrypt(json.dumps(value,allow_nan=False,separators=(",",":"),ensure_ascii=False).encode("utf-8"))

    def decrypt_json(self,token,ttl=None):
        def unique_pairs(pairs):
            result={}
            for key,value in pairs:
                if key in result:raise ValueError("Duplicate encrypted JSON field")
                result[key]=value
            return result
        def invalid_constant(value):raise ValueError("Nonfinite encrypted JSON value")
        def finite_float(value):
            import math
            number=float(value)
            if not math.isfinite(number):raise ValueError("Nonfinite encrypted JSON value")
            return number
        value=json.loads(self.decrypt(token,ttl=ttl),object_pairs_hook=unique_pairs,
                         parse_constant=invalid_constant,parse_float=finite_float)
        json.dumps(value,ensure_ascii=False,allow_nan=False).encode("utf-8")
        return value


    def encrypt_many(self, values):
        if not isinstance(values,(list,tuple)) or len(values)>100 or any(not isinstance(v,bytes) or len(v)>1048576 for v in values):
            raise ValueError("Invalid encryption batch")
        return tuple(self.encrypt(v) for v in values)

    def decrypt_many(self, tokens, *, ttl=None):
        if ttl is not None and (type(ttl) is not int or ttl<0):
            raise ValueError("Invalid encryption lifetime")
        if not isinstance(tokens,(list,tuple)) or len(tokens)>100 or any(not isinstance(t,str) or len(t)>1500000 for t in tokens):
            raise ValueError("Invalid token batch")
        return tuple(self.decrypt(t,ttl=ttl) for t in tokens)

    def rotate_many(self, tokens):
        if not isinstance(tokens,(list,tuple)) or len(tokens)>100 or any(not isinstance(t,str) or len(t)>1500000 for t in tokens):
            raise ValueError("Invalid token batch")
        return tuple(self.rotate(t) for t in tokens)

    def validate_many(self, tokens, *, ttl=None):
        if ttl is not None and (type(ttl) is not int or ttl<0):
            raise ValueError("Invalid encryption lifetime")
        if not isinstance(tokens,(list,tuple)) or len(tokens)>100:
            raise ValueError("Invalid token batch")
        return tuple(isinstance(t,str) and len(t)<=1500000 and self.is_valid(t,ttl=ttl) for t in tokens)

    def encrypt_fields(self, values):
        from collections.abc import Mapping
        if not isinstance(values,Mapping) or len(values)>100 or any(not isinstance(k,str) or not k or not isinstance(v,bytes) or len(v)>1048576 for k,v in values.items()):
            raise ValueError("Invalid encrypted field mapping")
        return dict(zip(values,self.encrypt_many(list(values.values())),strict=True))

    def decrypt_fields(self, tokens, *, ttl=None):
        from collections.abc import Mapping
        if not isinstance(tokens,Mapping) or len(tokens)>100 or any(not isinstance(k,str) or not k for k in tokens):
            raise ValueError("Invalid encrypted field mapping")
        return dict(zip(tokens,self.decrypt_many(list(tokens.values()),ttl=ttl),strict=True))

    def rotate_fields(self, tokens):
        from collections.abc import Mapping
        if not isinstance(tokens,Mapping) or len(tokens)>100 or any(not isinstance(k,str) or not k for k in tokens):
            raise ValueError("Invalid encrypted field mapping")
        return dict(zip(tokens,self.rotate_many(list(tokens.values())),strict=True))

    def encrypt_bounded(self, data, *, maximum_bytes=1048576):
        if type(maximum_bytes) is not int or not 0<=maximum_bytes<=1048576 or not isinstance(data,bytes) or len(data)>maximum_bytes:
            raise ValueError("Invalid plaintext budget")
        return self.encrypt(data)

    def decrypt_bounded(self, token, *, maximum_bytes=1048576, ttl=None):
        if type(maximum_bytes) is not int or not 0<=maximum_bytes<=1048576 or not isinstance(token,str) or len(token)>1500000:
            raise ValueError("Invalid encrypted data budget")
        data=self.decrypt(token,ttl=ttl)
        if len(data)>maximum_bytes:
            raise ValueError("Plaintext exceeds budget")
        return data

    def encrypt_json_bounded(self,value,*,maximum_bytes=1048576):
        raw=json.dumps(value,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode("utf-8")
        return self.encrypt_bounded(raw,maximum_bytes=maximum_bytes)

    def decrypt_json_bounded(self,token,*,maximum_bytes=1048576,ttl=None):
        raw=self.decrypt_bounded(token,maximum_bytes=maximum_bytes,ttl=ttl)
        def pairs(items):
            result={}
            for k,v in items:
                if k in result:raise ValueError("Duplicate encrypted JSON field")
                result[k]=v
            return result
        value=json.loads(raw,object_pairs_hook=pairs)
        json.dumps(value,allow_nan=False,ensure_ascii=False).encode("utf-8")
        return value

    def reencrypt_with(self, token, destination, *, ttl=None, maximum_bytes=1048576):
        """Move data to a different key ring after authenticating the original."""
        if not isinstance(destination,Encryption):
            raise TypeError("Expected destination encryption service")
        return destination.encrypt_bounded(self.decrypt_bounded(token,maximum_bytes=maximum_bytes,ttl=ttl),maximum_bytes=maximum_bytes)


def digest(value): return hashlib.sha256(value.encode()).hexdigest()

class Signer:
    def __init__(self,key):
        if not isinstance(key,bytes) or len(key)<32: raise ValueError('Signing key must contain at least 32 bytes')
        self.key=key
    def sign(self,value,ttl=300):
        if type(ttl) is not int or not 1<=ttl<=365*86400:raise ValueError("Invalid signing lifetime")
        raw=base64.urlsafe_b64encode(json.dumps([value,int(time.time())+ttl],separators=(',',':'),allow_nan=False,ensure_ascii=False).encode("utf-8")).decode()
        if len(raw)+65>1048576:raise ValueError('Signed value exceeds token budget')
        return raw+'.'+hmac.new(self.key,raw.encode(),hashlib.sha256).hexdigest()
    def sign_for(self,purpose,value,ttl=300):
        """Sign a value for an explicit application purpose."""
        if not isinstance(purpose,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",purpose):
            raise ValueError("Invalid signing purpose")
        return self.sign({"purpose":purpose,"value":value},ttl=ttl)

    def is_valid(self,token,*,purpose=None):
        """Check a signed token without exposing its decoded value."""
        try:
            if purpose is None:self.verify(token)
            else:self.verify_for(purpose,token)
        except (ValueError,TypeError,RecursionError):
            return False
        return True

    def verify_for(self,purpose,token):
        if not isinstance(purpose,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}",purpose):
            raise ValueError("Invalid signing purpose")
        payload=self.verify(token)
        if not isinstance(payload,dict) or set(payload)!={"purpose","value"} or payload["purpose"]!=purpose:
            raise ValueError("Invalid signed purpose")
        return payload["value"]

    def verify(self,token):
        if not isinstance(token,str) or len(token)>1048576 or not re.fullmatch(r"[A-Za-z0-9_=-]+\.[0-9a-f]{64}",token):
            raise ValueError('Invalid or expired signature')
        try:
            raw,mac=token.rsplit('.',1)
            if not hmac.compare_digest(hmac.new(self.key,raw.encode(),hashlib.sha256).hexdigest(),mac): raise ValueError
            def pairs(items):
                result={}
                for key,item in items:
                    if key in result:raise ValueError("Duplicate signed JSON key")
                    result[key]=item
                return result
            def constant(value):raise ValueError("Nonfinite signed JSON value")
            def number(value):
                import math
                result=float(value)
                if not math.isfinite(result):raise ValueError("Nonfinite signed JSON value")
                return result
            value,expires=json.loads(base64.urlsafe_b64decode(raw),object_pairs_hook=pairs,parse_constant=constant,parse_float=number)
            json.dumps(value,ensure_ascii=False,allow_nan=False).encode("utf-8")
            if type(expires) is not int or expires<=time.time(): raise ValueError
            return value
        except (ValueError,TypeError,UnicodeError,RecursionError): raise ValueError('Invalid or expired signature') from None

    def sign_many(self,values,*,ttl=300):
        if type(ttl) is not int or not 1<=ttl<=365*86400:raise ValueError("Invalid signing lifetime")
        if not isinstance(values,(tuple,list)) or len(values)>100: raise ValueError('Invalid signing batch')
        return tuple(self.sign(value,ttl=ttl) for value in values)

    def verify_many(self,tokens):
        if not isinstance(tokens,(tuple,list)) or len(tokens)>100: raise ValueError('Invalid token batch')
        return tuple(self.verify(token) for token in tokens)

    def sign_many_for(self,purpose,values,*,ttl=300):
        if type(ttl) is not int or not 1<=ttl<=365*86400:raise ValueError("Invalid signing lifetime")
        if not isinstance(values,(tuple,list)) or not 1<=len(values)<=100: raise ValueError('Invalid signing batch')
        return tuple(self.sign_for(purpose,value,ttl=ttl) for value in values)

    def verify_many_for(self,purpose,tokens):
        if not isinstance(tokens,(tuple,list)) or not 1<=len(tokens)<=100: raise ValueError('Invalid token batch')
        return tuple(self.verify_for(purpose,token) for token in tokens)

    def verify_expected(self,token,expected,*,purpose=None):
        from .json_serialization import json_equal
        value=self.verify(token) if purpose is None else self.verify_for(purpose,token)
        if not json_equal(value,expected): raise ValueError('Unexpected signed value')
        return value

    def verify_field(self,purpose,token,key,expected):
        from .json_serialization import json_equal
        if not isinstance(key,str) or not key:
            raise ValueError("Invalid signed field selector")
        value=self.verify_for(purpose,token)
        if not isinstance(value,dict) or key not in value or not json_equal(value[key],expected): raise ValueError('Unexpected signed field')
        return value

    def verify_object(self,purpose,token):
        value=self.verify_for(purpose,token)
        if not isinstance(value,dict): raise ValueError('Expected signed object')
        return value

    def verify_array(self,purpose,token):
        value=self.verify_for(purpose,token)
        if not isinstance(value,list): raise ValueError('Expected signed array')
        return value

    def validate_many(self,tokens,*,purpose=None):
        if not isinstance(tokens,(tuple,list)) or len(tokens)>100: raise ValueError('Invalid token batch')
        return tuple(self.is_valid(token,purpose=purpose) for token in tokens)

    def verify_allowed_fields(self,purpose,token,fields):
        if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=100 or any(not isinstance(k,str) or not k for k in fields) or len(set(fields))!=len(fields): raise ValueError('Invalid fields')
        allowed=frozenset(fields)
        value=self.verify_object(purpose,token)
        if not value.keys()<=allowed: raise ValueError('Unexpected signed fields')
        return value


    def sign_claims(self, purpose, claims, *, audience, ttl=300):
        from collections.abc import Mapping
        if not isinstance(audience,str) or not 1<=len(audience)<=256 or not isinstance(claims,Mapping) or len(claims)>100 or any(not isinstance(k,str) or not k for k in claims):
            raise ValueError("Invalid claims")
        return self.sign_for(purpose,{"audience":audience,"claims":dict(claims)},ttl=ttl)

    def verify_claims(self, purpose, token, *, audience):
        if not isinstance(audience,str) or not 1<=len(audience)<=256:
            raise ValueError("Invalid audience")
        value=self.verify_object(purpose,token)
        if set(value)!={"audience","claims"} or value["audience"]!=audience or not isinstance(value["claims"],dict) or len(value["claims"])>100 or any(not k for k in value["claims"]):
            raise ValueError("Invalid signed claims")
        return value["claims"]

    def sign_identity_claims(self,purpose,claims,*,issuer,subject,audience,ttl=300):
        from collections.abc import Mapping
        for value in (issuer,subject,audience):
            if not isinstance(value,str) or not value.strip() or len(value)>256:
                raise ValueError("Invalid identity claim")
        if not isinstance(claims,Mapping) or set(claims)&{"iss","sub"}:
            raise ValueError("Reserved identity claims")
        return self.sign_claims(purpose,{**claims,"iss":issuer,"sub":subject},audience=audience,ttl=ttl)

    def verify_identity_claims(self,purpose,token,*,issuer,subject,audience):
        for value in (issuer,subject,audience):
            if not isinstance(value,str) or not value.strip() or len(value)>256:
                raise ValueError("Invalid identity claim")
        claims=self.verify_claims(purpose,token,audience=audience)
        if claims.get("iss")!=issuer or claims.get("sub")!=subject:
            raise ValueError("Unexpected signed identity")
        return {k:v for k,v in claims.items() if k not in ("iss","sub")}

    def project_verified_fields(self,purpose,token,fields):
        if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=64 or any(not isinstance(k,str) or not k or len(k)>128 for k in fields) or len(set(fields))!=len(fields):
            raise ValueError("Invalid field selection")
        value=self.verify_object(purpose,token)
        if any(k not in value for k in fields):raise ValueError("Missing signed field")
        return {k:value[k] for k in fields}

    def verify_required_fields(self, purpose, token, fields):
        if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=100 or any(not isinstance(k,str) or not k for k in fields) or len(set(fields))!=len(fields):
            raise ValueError("Invalid required fields")
        value=self.verify_object(purpose,token)
        if not set(fields)<=value.keys():
            raise ValueError("Missing signed fields")
        return value

    def verify_exact_fields(self, purpose, token, fields):
        if isinstance(fields,(list,tuple)):fields=tuple(fields)
        value=self.verify_required_fields(purpose,token,fields)
        if set(value)!=set(fields):
            raise ValueError("Unexpected signed fields")
        return value

    def verify_typed(self, purpose, token, expected_type):
        if expected_type not in (str,int,float,bool,list,dict,type(None)):
            raise ValueError("Unsupported JSON type")
        value=self.verify_for(purpose,token)
        if type(value) is not expected_type:
            raise ValueError("Unexpected signed type")
        return value

    def verify_typed_fields(self, purpose, token, types, *, exact=False):
        from collections.abc import Mapping
        if type(exact) is not bool or not isinstance(types,Mapping) or not 1<=len(types)<=100 or any(t not in (str,int,float,bool,list,dict,type(None)) for t in types.values()):
            raise ValueError("Invalid field type contract")
        types=dict(types)
        value=self.verify_required_fields(purpose,token,list(types))
        if exact and set(value)!=set(types):
            raise ValueError("Unexpected signed fields")
        if any(type(value[k]) is not t for k,t in types.items()):
            raise ValueError("Unexpected signed field type")
        return value

    def verify_fields_equal(self, purpose, token, expected):
        from collections.abc import Mapping
        from .json_serialization import json_equal
        if not isinstance(expected,Mapping) or not 1<=len(expected)<=100:
            raise ValueError("Invalid expected fields")
        from copy import deepcopy
        expected=deepcopy(dict(expected))
        value=self.verify_required_fields(purpose,token,list(expected))
        if any(not json_equal(value[k],v) for k,v in expected.items()):
            raise ValueError("Unexpected signed value")
        return value

    def sign_subject(self, purpose, subject, *, ttl=300):
        if not isinstance(subject,str) or not 1<=len(subject)<=256:
            raise ValueError("Invalid subject")
        return self.sign_for(purpose,{"subject":subject},ttl=ttl)

    def verify_subject(self, purpose, token, subject):
        if not isinstance(subject,str) or not 1<=len(subject)<=256:
            raise ValueError("Invalid subject")
        value=self.verify_exact_fields(purpose,token,["subject"])
        if value["subject"]!=subject:
            raise ValueError("Unexpected signed subject")
        return subject

    def verify_with(self, purpose, token, predicate):
        from .orm_tools import sync_call
        if not callable(predicate):
            raise TypeError("Expected predicate")
        value=self.verify_for(purpose,token)
        if sync_call(predicate,value) is not True:
            raise ValueError("Signed value rejected")
        return value


class SigningKeyRing:
    """Sign with the active key and verify using explicitly identified retained keys."""
    def __init__(self,keys,active):
        from collections.abc import Mapping
        if not isinstance(keys,Mapping) or not 1<=len(keys)<=32 or not isinstance(active,str) or active not in keys:
            raise ValueError("Invalid signing key ring")
        if any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}",k) for k in keys):
            raise ValueError("Invalid signing key identity")
        self._signers={k:Signer(v) for k,v in keys.items()}
        self.active=active

    def sign_for(self,purpose,value,*,ttl=300):
        return self.active+"."+self._signers[self.active].sign_for(purpose,{"kid":self.active,"data":value},ttl=ttl)

    def verify_for(self,purpose,token):
        if not isinstance(token,str) or len(token)>1048610:
            raise ValueError("Invalid signed token")
        kid,separator,payload=token.partition(".")
        if not separator or kid not in self._signers:
            raise ValueError("Unknown signing key")
        value=self._signers[kid].verify_for(purpose,payload)
        if not isinstance(value,dict) or set(value)!={"kid","data"} or value["kid"]!=kid:
            raise ValueError("Invalid signed key binding")
        return value["data"]


class PurposeRestrictedSigner:
    """Expose a fixed set of application signing purposes."""
    def __init__(self,signer,purposes):
        if not isinstance(signer,Signer):
            raise TypeError("Expected Signer")
        if not isinstance(purposes,(list,tuple)) or not 1<=len(purposes)<=64:
            raise ValueError("Invalid purpose selection")
        if any(not isinstance(p,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,64}",p) for p in purposes) or len(set(purposes))!=len(purposes):
            raise ValueError("Invalid purpose selection")
        self._signer=signer
        self._purposes=frozenset(purposes)

    def _check(self,purpose):
        if not isinstance(purpose,str) or purpose not in self._purposes:
            raise PermissionError("Signing purpose denied")

    def sign_for(self,purpose,value,*,ttl=300):
        self._check(purpose)
        return self._signer.sign_for(purpose,value,ttl=ttl)

    def verify_for(self,purpose,token):
        self._check(purpose)
        return self._signer.verify_for(purpose,token)


class BrowserSession(Model):
    __tablename__='browser_sessions'
    digest:Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),index=True)
    csrf:Mapped[str]=mapped_column(String(64))
    expires:Mapped[int]=mapped_column(Integer,index=True)

def _session_mutation_count(session, statement):
    result=session.execute(statement)
    try:return result.rowcount
    finally:result.close()


class Sessions:
    def __init__(self,db,*,secure=True,ttl=3600,cookie='pyweb_session',remember_ttl=30*86400):
        if type(secure) is not bool or type(ttl) is not int or not 1<=ttl<=365*86400:
            raise ValueError("Invalid session settings")
        if not isinstance(cookie,str) or not re.fullmatch(r"[A-Za-z0-9_!#$%&'*+.^`|~-]{1,128}",cookie):
            raise ValueError("Invalid session cookie name")
        if type(remember_ttl) is not int or not ttl<=remember_ttl<=365*86400:
            raise ValueError('Invalid remember session lifetime')
        lower=cookie.lower()
        prefixes=("__host-","__secure-","__http-","__host-http-")
        if lower.startswith(prefixes):
            if not secure:
                raise ValueError("Prefixed session cookies require secure transport")
            canonical=("__Host-Http-","__Host-","__Secure-","__Http-")
            if not cookie.startswith(canonical):
                raise ValueError("Use canonical secure cookie prefix")
            prefix=next(p for p in canonical if cookie.startswith(p))
            if len(cookie)==len(prefix):
                raise ValueError("Missing session cookie suffix")
        if lower in ("path","domain","secure","httponly","samesite","expires","max-age","partitioned"):
            raise ValueError("Reserved session cookie name")
        self.db=db; self.secure=secure; self.ttl=ttl; self.cookie=cookie; self.remember_ttl=remember_ttl
    def request_token(self,request):
        """Reject ambiguous authentication cookies without rejecting unrelated duplicates."""
        headers=request.headers.getlist("cookie")
        if len(headers)>32 or sum(len(value) for value in headers)>16384:
            raise HTTPException(401,"Invalid session")
        values=[]
        for header in headers:
            for part in header.split(";"):
                name,separator,value=part.strip().partition("=")
                if name.strip()!=self.cookie:continue
                if not separator:raise HTTPException(401,"Invalid session")
                values.append(value.strip())
        if len(values)>1:raise HTTPException(401,"Ambiguous session cookie")
        if not values:return None
        raw=values[0]
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}",raw):raise HTTPException(401,"Invalid session")
        return raw

    def create(self,session,user_id,response,previous=None,*,remember=False):
        if type(remember) is not bool:raise ValueError('Invalid remember selection')
        lifetime=self.remember_ttl if remember else self.ttl
        if type(user_id) is not int or not 1<=user_id<2**63:
            raise ValueError("Invalid user identity")
        if isinstance(previous,str) and re.fullmatch(r'[A-Za-z0-9_-]{43}',previous):
            result=session.execute(delete(BrowserSession).where(BrowserSession.digest==digest(previous),BrowserSession.user_id==user_id))
            result.close()
        raw=secrets.token_urlsafe(32); csrf=base64.urlsafe_b64encode(hmac.new(raw.encode(),b'pyweb-spa-csrf-v1',hashlib.sha256).digest()).decode().rstrip('=')
        session.add(BrowserSession(digest=digest(raw),user_id=user_id,csrf=digest(csrf),expires=int(time.time())+lifetime))
        response.set_cookie(self.cookie,raw,max_age=lifetime if remember else None,httponly=True,secure=self.secure,samesite='strict',path='/')
        response.headers['Cache-Control']='no-store'
        return csrf
    def current(self,request:Request):
        if request.headers.getlist('authorization'):raise HTTPException(401,'Browser session required')
        raw=self.request_token(request)
        if not raw: raise HTTPException(401,'Session required')
        if not isinstance(raw,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',raw):
            raise HTTPException(401,'Invalid session')
        with self.db.transaction() as s:
            row=s.get(BrowserSession,digest(raw))
            if not row or row.expires<=time.time(): raise HTTPException(401,'Invalid session')
            if request.method not in ('GET','HEAD','OPTIONS'):
                values=request.headers.getlist('X-CSRF-Token')
                csrf=values[0] if len(values)==1 else None
                if not isinstance(csrf,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',csrf) or not hmac.compare_digest(row.csrf,digest(csrf)):
                    raise HTTPException(403,'Invalid CSRF token')
            return row.user_id
    def restore(self,request):
        """Read the live principal and CSRF value from one credential snapshot."""
        from .auth import User
        if request.headers.getlist("authorization"):
            raise HTTPException(401,"Browser session required")
        raw=self.request_token(request) or ""
        if not isinstance(raw,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",raw):
            raise HTTPException(401,"Invalid session")
        csrf=base64.urlsafe_b64encode(hmac.new(raw.encode(),b'pyweb-spa-csrf-v1',hashlib.sha256).digest()).decode().rstrip('=')
        with self.db.transaction() as s:
            result=s.execute(select(User.id,User.email,BrowserSession.csrf,BrowserSession.expires)
                .join(BrowserSession,BrowserSession.user_id==User.id)
                .where(BrowserSession.digest==digest(raw),BrowserSession.expires>int(time.time()))).first()
            if result is None:raise HTTPException(401,"Invalid session")
            uid,email,stored,expiry=result
            if not hmac.compare_digest(stored,digest(csrf)):
                raise HTTPException(409,"Session must be renewed")
            return {"user":{"id":uid,"email":email},"csrf_token":csrf,"expires":expiry}
    def csrf_token(self,request,user_id):
        raw=self.request_token(request) or ''
        if not re.fullmatch(r'[A-Za-z0-9_-]{43}',raw):raise HTTPException(401,'Invalid session')
        csrf=base64.urlsafe_b64encode(hmac.new(raw.encode(),b'pyweb-spa-csrf-v1',hashlib.sha256).digest()).decode().rstrip('=')
        with self.db.transaction() as s:
            row=s.get(BrowserSession,digest(raw))
            if not row or row.user_id!=user_id or row.expires<=time.time():raise HTTPException(401,'Invalid session')
            if not hmac.compare_digest(row.csrf,digest(csrf)):raise HTTPException(409,'Session must be renewed')
        return csrf
    def revoke(self,request,response):
        raw=self.request_token(request)
        if isinstance(raw,str) and re.fullmatch(r'[A-Za-z0-9_-]{43}',raw):
            with self.db.transaction() as s:
                result=s.execute(delete(BrowserSession).where(BrowserSession.digest==digest(raw)))
                result.close()
        response.delete_cookie(self.cookie,path='/',secure=self.secure,httponly=True,samesite='strict')
        response.headers['Cache-Control']='no-store'
    def revoke_user(self,user_id,*,except_token=None):
        if except_token is not None and (not isinstance(except_token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",except_token)):
            raise ValueError("Invalid session exception token")
        """Trusted account-management operation; authorization belongs to the caller."""
        if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError("Invalid user identity")
        conditions=[BrowserSession.user_id==user_id]
        if except_token is not None:
            if not isinstance(except_token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",except_token):
                raise ValueError("Invalid preserved session token")
            conditions.append(BrowserSession.digest!=digest(except_token))
        with self.db.transaction() as s:
            return _session_mutation_count(s, delete(BrowserSession).where(*conditions))

    def active_count(self,user_id):
        """Count unexpired sessions for a trusted account identity."""
        if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError("Invalid user identity")
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(BrowserSession).where(
                BrowserSession.user_id==user_id,BrowserSession.expires>int(time.time())))

    def expired_count(self,user_id):
        if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError("Invalid user identity")
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(BrowserSession).where(BrowserSession.user_id==user_id,BrowserSession.expires<=int(time.time())))

    def active_counts(self,user_ids):
        if not isinstance(user_ids,(tuple,list)) or len(user_ids)>500 or any(type(id) is not int or not 1<=id<2**63 for id in user_ids) or len(set(user_ids))!=len(user_ids):raise ValueError("Invalid user selection")
        if not user_ids:return {}
        with self.db.transaction() as s:
            counts=dict(s.execute(select(BrowserSession.user_id,func.count()).where(BrowserSession.user_id.in_(user_ids),BrowserSession.expires>int(time.time())).group_by(BrowserSession.user_id)).all())
        return {id:counts.get(id,0) for id in user_ids}

    def revoke_token(self,user_id,token):
        """Trusted account management: revoke a known token only for its owner."""
        if type(user_id) is not int or not 1<=user_id<2**63 or not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",token):raise ValueError("Invalid session identity")
        with self.db.transaction() as s:
            result=s.execute(delete(BrowserSession).where(BrowserSession.user_id==user_id,BrowserSession.digest==digest(token)))
            try:return result.rowcount==1
            finally:result.close()

    def remaining(self,user_id,token):
        """Return the remaining lifetime of an owner-scoped token without exposing secrets."""
        if type(user_id) is not int or not 1<=user_id<2**63 or not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",token):raise ValueError("Invalid session identity")
        with self.db.transaction() as s:
            expiry=s.scalar(select(BrowserSession.expires).where(BrowserSession.user_id==user_id,BrowserSession.digest==digest(token)))
        return max(0,expiry-int(time.time())) if expiry is not None else None

    def active_expirations(self,user_id,*,limit=100):
        """Return bounded expiry metadata, never session identifiers or CSRF values."""
        if type(user_id) is not int or not 1<=user_id<2**63 or type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid session selection")
        with self.db.transaction() as s:
            result=s.scalars(select(BrowserSession.expires).where(BrowserSession.user_id==user_id,BrowserSession.expires>int(time.time())).order_by(BrowserSession.expires).limit(limit))
            try:return list(result)
            finally:result.close()

    def _user_selection(self,user_ids):
        if not isinstance(user_ids,(list,tuple)) or len(user_ids)>500 or any(type(id) is not int or not 1<=id<2**63 for id in user_ids) or len(set(user_ids))!=len(user_ids):raise ValueError("Invalid account selection")
        return tuple(user_ids)

    def expired_counts(self,user_ids):
        ids=self._user_selection(user_ids)
        if not ids:return {}
        with self.db.transaction() as s:
            counts=dict(s.execute(select(BrowserSession.user_id,func.count()).where(BrowserSession.user_id.in_(ids),BrowserSession.expires<=int(time.time())).group_by(BrowserSession.user_id)).all())
        return {id:counts.get(id,0) for id in ids}

    def revoke_users(self,user_ids):
        """Trusted administrator only; revoke selected accounts' sessions."""
        ids=self._user_selection(user_ids)
        if not ids:return 0
        with self.db.transaction() as s:return _session_mutation_count(s, delete(BrowserSession).where(BrowserSession.user_id.in_(ids)))

    def prune_users(self,user_ids):
        ids=self._user_selection(user_ids)
        if not ids:return 0
        with self.db.transaction() as s:return _session_mutation_count(s, delete(BrowserSession).where(BrowserSession.user_id.in_(ids),BrowserSession.expires<=int(time.time())))

    def has_active(self,user_id):
        return self.active_count(user_id)>0

    def earliest_active_expiry(self,user_id):
        if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError("Invalid user identity")
        with self.db.transaction() as s:return s.scalar(select(func.min(BrowserSession.expires)).where(BrowserSession.user_id==user_id,BrowserSession.expires>int(time.time())))

    def prune_batch(self,*,limit=500):
        """Remove a bounded batch of expired sessions without exposing session secrets."""
        if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid prune limit")
        cutoff=int(time.time())
        with self.db.transaction() as s:
            ids=list(s.scalars(select(BrowserSession.digest).where(BrowserSession.expires<=cutoff)
                .order_by(BrowserSession.digest).limit(limit+1)))
            if not ids:return {"removed":0,"more":False}
            removed=_session_mutation_count(s, delete(BrowserSession).where(BrowserSession.digest.in_(ids[:limit]),
                BrowserSession.expires<=cutoff))
            return {"removed":removed,"more":len(ids)>limit}

    def prune_user(self,user_id):
        """Delete only expired browser sessions belonging to a trusted account identity."""
        if type(user_id) is not int or not 1<=user_id<2**63:
            raise ValueError("Invalid user identity")
        with self.db.transaction() as s:
            return _session_mutation_count(s, delete(BrowserSession).where(BrowserSession.user_id==user_id,
                BrowserSession.expires<=int(time.time())))

    def prune(self):
        with self.db.transaction() as s: return _session_mutation_count(s, delete(BrowserSession).where(BrowserSession.expires<=int(time.time())))


    def total_count(self,user_id):
        self._user_selection([user_id])
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(BrowserSession).where(BrowserSession.user_id==user_id))

    def latest_active_expiry(self,user_id):
        self._user_selection([user_id])
        with self.db.transaction() as s:
            return s.scalar(select(func.max(BrowserSession.expires)).where(BrowserSession.user_id==user_id,BrowserSession.expires>int(time.time())))

    def account_inventory(self,user_ids):
        from sqlalchemy import case
        ids=self._user_selection(user_ids)
        now=int(time.time())
        with self.db.transaction() as s:
            rows=s.execute(select(BrowserSession.user_id,func.count(),func.sum(case((BrowserSession.expires>now,1),else_=0))).where(BrowserSession.user_id.in_(ids)).group_by(BrowserSession.user_id)).all()
        result={uid:{"total":0,"active":0,"expired":0} for uid in ids}
        for uid,total,active in rows:
            result[uid]={"total":total,"active":active,"expired":total-active}
        return result

    def active_user_page(self,*,after=0,limit=100):
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid account page")
        with self.db.transaction() as s:
            rows=list(s.scalars(select(BrowserSession.user_id).where(BrowserSession.user_id>after,BrowserSession.expires>int(time.time())).distinct().order_by(BrowserSession.user_id).limit(limit+1)))
        return {"users":tuple(rows[:limit]),"next_cursor":rows[limit-1] if len(rows)>limit else None}

    def expired_user_page(self,*,after=0,limit=100):
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid account page")
        with self.db.transaction() as s:
            rows=list(s.scalars(select(BrowserSession.user_id).where(BrowserSession.user_id>after,BrowserSession.expires<=int(time.time())).distinct().order_by(BrowserSession.user_id).limit(limit+1)))
        return {"users":tuple(rows[:limit]),"next_cursor":rows[limit-1] if len(rows)>limit else None}

    def expires_within(self,user_id,seconds):
        self._user_selection([user_id])
        if type(seconds) is not int or not 1<=seconds<=365*86400:
            raise ValueError("Invalid expiry window")
        now=int(time.time())
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(BrowserSession).where(BrowserSession.user_id==user_id,BrowserSession.expires>now,BrowserSession.expires<=now+seconds))

    def revoke_tokens(self,user_id,tokens):
        self._user_selection([user_id])
        if not isinstance(tokens,(tuple,list)) or len(tokens)>100 or any(not isinstance(t,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",t) for t in tokens) or len(set(tokens))!=len(tokens):
            raise ValueError("Invalid token selection")
        if not tokens:return 0
        with self.db.transaction() as s:
            result=s.execute(delete(BrowserSession).where(BrowserSession.user_id==user_id,BrowserSession.digest.in_([digest(t) for t in tokens])))
            try:return result.rowcount
            finally:result.close()

    def active_token(self,user_id,token):
        remaining=self.remaining(user_id,token)
        return remaining is not None and remaining>0

    def prune_user_batch(self,user_id,*,limit=100):
        self._user_selection([user_id])
        if type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid prune limit")
        now=int(time.time())
        with self.db.transaction() as s:
            result=s.scalars(select(BrowserSession.digest).where(BrowserSession.user_id==user_id,BrowserSession.expires<=now).order_by(BrowserSession.digest).limit(limit+1))
            try:ids=list(result)
            finally:result.close()
            if not ids:return {"removed":0,"more":False}
            result=s.execute(delete(BrowserSession).where(BrowserSession.user_id==user_id,BrowserSession.digest.in_(ids[:limit]),BrowserSession.expires<=now))
            try:removed=result.rowcount
            finally:result.close()
        return {"removed":removed,"more":len(ids)>limit}

    def revoke_expiring(self,user_id,seconds):
        self._user_selection([user_id])
        if type(seconds) is not int or not 1<=seconds<=365*86400:
            raise ValueError("Invalid expiry window")
        now=int(time.time())
        with self.db.transaction() as s:
            return _session_mutation_count(s, delete(BrowserSession).where(BrowserSession.user_id==user_id,BrowserSession.expires>now,BrowserSession.expires<=now+seconds))
