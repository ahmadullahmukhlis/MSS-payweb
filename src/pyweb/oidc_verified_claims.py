import time
from urllib.parse import urlsplit

class ClaimsPolicy:
    def __init__(self,issuer,client_id,*,clock=time.time,leeway=30):
        parts=urlsplit(issuer)
        if parts.scheme!="https" or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:raise ValueError("Invalid issuer")
        if not isinstance(client_id,str) or not client_id or type(leeway) is not int or not 0<=leeway<=120:raise ValueError("Invalid client policy")
        self.issuer,self.client_id,self.clock,self.leeway=issuer,client_id,clock,leeway
    def discovery_url(self):
        return self.issuer.rstrip("/")+"/.well-known/openid-configuration"
    def validate(self,claims,*,nonce):
        if claims.get("iss")!=self.issuer or not isinstance(nonce,str) or not nonce or claims.get("nonce")!=nonce:raise ValueError("Issuer or nonce mismatch")
        aud=claims.get("aud")
        aud=[aud] if isinstance(aud,str) else aud
        if not isinstance(aud,list) or self.client_id not in aud or any(not isinstance(x,str) for x in aud):raise ValueError("Invalid audience")
        if (len(aud)>1 or "azp" in claims) and claims.get("azp")!=self.client_id:raise ValueError("Invalid authorized party")
        now=self.clock()
        for key in ("exp","iat"):
            if type(claims.get(key)) is not int:raise ValueError("Invalid token timestamp")
        if claims["exp"]<=now-self.leeway or claims["iat"]>now+self.leeway or claims["iat"]>=claims["exp"]:raise ValueError("Expired or invalid token")
        if "nbf" in claims and (type(claims["nbf"]) is not int or claims["nbf"]>now+self.leeway):raise ValueError("Token not active")
        subject=claims.get("sub")
        if not isinstance(subject,str) or not subject:raise ValueError("Invalid subject")
        return subject

def claims_audiences(claims):
    if not isinstance(claims,dict):raise ValueError('Invalid claims')
    aud=claims.get('aud');rows=[aud] if isinstance(aud,str) else aud
    if not isinstance(rows,list) or not 1<=len(rows)<=100 or any(not isinstance(v,str) or not v or len(v)>1024 for v in rows) or len(set(rows))!=len(rows):raise ValueError('Invalid audience')
    return tuple(rows)

def claims_token_age(policy,claims,*,nonce,maximum_age):
    if type(maximum_age) is not int or not 1<=maximum_age<=86400:raise ValueError('Invalid token age')
    policy.validate(claims,nonce=nonce);age=policy.clock()-claims['iat']
    if age>maximum_age+policy.leeway:raise ValueError('Token exceeds age policy')
    return max(0,age)

def claims_authentication_age(policy,claims,*,nonce,maximum_age):
    if type(maximum_age) is not int or not 0<=maximum_age<=86400:raise ValueError('Invalid authentication age')
    policy.validate(claims,nonce=nonce);auth=claims.get('auth_time');now=policy.clock()
    if type(auth) is not int or auth>claims['iat'] or auth>now+policy.leeway or now-auth>maximum_age+policy.leeway:raise ValueError('Authentication not recent')
    return max(0,now-auth)

def claims_methods(claims):
    rows=claims.get('amr') if isinstance(claims,dict) else None
    if not isinstance(rows,list) or not 1<=len(rows)<=32 or any(not isinstance(v,str) or not v or len(v)>80 for v in rows) or len(set(rows))!=len(rows):raise ValueError('Invalid authentication methods')
    return frozenset(rows)

def claims_require_methods(claims,required):
    if not isinstance(required,(tuple,list)) or not required or any(not isinstance(v,str) or not v for v in required):raise ValueError('Invalid method policy')
    methods=claims_methods(claims)
    if not set(required)<=methods:raise ValueError('Authentication method missing')
    return methods

def claims_require_acr(claims,allowed):
    if not isinstance(allowed,(tuple,list)) or not allowed or any(not isinstance(v,str) or not v for v in allowed):raise ValueError('Invalid assurance policy')
    if claims.get('acr') not in allowed:raise ValueError('Authentication assurance denied')
    return claims['acr']

def oidc_half_hash(value,algorithm):
    import hashlib,base64
    if algorithm not in ('RS256','RS384','RS512','PS256','PS384','PS512','ES256','ES384','ES512') or not isinstance(value,str) or not value.isascii() or not 1<=len(value)<=8192:raise ValueError('Invalid hash input')
    digest=hashlib.new('sha'+algorithm[-3:],value.encode('ascii')).digest()
    return base64.urlsafe_b64encode(digest[:len(digest)//2]).rstrip(b'=').decode('ascii')

def claims_require_hash(claims,claim,value,*,algorithm):
    import hmac
    if claim not in ('at_hash','c_hash','s_hash'):raise ValueError('Invalid hash claim')
    actual=claims.get(claim)
    if not isinstance(actual,str) or not actual.isascii() or not hmac.compare_digest(actual,oidc_half_hash(value,algorithm)):raise ValueError('Token binding mismatch')
    return True

def verified_subject_key(policy,claims,*,nonce):
    subject=policy.validate(claims,nonce=nonce);claims_audiences(claims)
    if len(subject)>255:raise ValueError('Subject too long')
    return (policy.issuer,subject)

def validate_claim_assurance(policy,claims,*,nonce,max_token_age=300,max_auth_age=None,methods=None,acr=None,bindings=None,algorithm=None):
    subject=verified_subject_key(policy,claims,nonce=nonce);claims_token_age(policy,claims,nonce=nonce,maximum_age=max_token_age)
    if max_auth_age is not None:claims_authentication_age(policy,claims,nonce=nonce,maximum_age=max_auth_age)
    if methods is not None:claims_require_methods(claims,methods)
    if acr is not None:claims_require_acr(claims,acr)
    if bindings is not None:
        if not isinstance(bindings,dict) or not bindings:raise ValueError('Invalid bindings')
        for claim,value in bindings.items():claims_require_hash(claims,claim,value,algorithm=algorithm)
    return subject
