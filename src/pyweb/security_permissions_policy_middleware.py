import re
from itertools import islice
def _features(values):
    if isinstance(values,(str,bytes)):raise ValueError("Expected feature collection")
    raw=tuple(islice(values,129))
    if len(raw)>128 or any(not isinstance(n,str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}",n) for n in raw):raise ValueError("Invalid feature names")
    return set(raw)
class PermissionsPolicy:
    def __init__(self,app,*,disabled,self_only=()):
        disabled,self_only=_features(disabled),_features(self_only)
        if not disabled and not self_only or disabled&self_only:raise ValueError("Conflicting feature policies")
        self.app=app
        self.value=", ".join(n+("=()" if n in disabled else "=(self)") for n in sorted(disabled|self_only)).encode("ascii")
    async def __call__(self,scope,receive,send):
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower()!=b"permissions-policy"]
                message={**message,"headers":headers+[(b"permissions-policy",self.value)]}
            await send(message)
        await self.app(scope,receive,wrapped if scope["type"]=="http" else send)

def validate_features(features):
    if not isinstance(features,(list,tuple,set,frozenset)) or not 1<=len(features)<=100 or any(not isinstance(n,str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}",n) for n in features):
        raise ValueError("Invalid feature names")
    return tuple(sorted(set(features)))

def disabled_policy(features):
    return ", ".join(n+"=()" for n in validate_features(features)).encode("ascii")

def parse_disabled_policy(value):
    if not isinstance(value,bytes) or not 1<=len(value)<=8192:
        raise ValueError("Invalid policy")
    names=[]
    for token in value.decode("ascii").split(","):
        match=re.fullmatch(r"([a-z][a-z0-9-]{0,63})=\(\)",token.strip())
        if not match:raise ValueError("Expected disabled-only policy")
        names.append(match.group(1))
    if len(set(names))!=len(names):raise ValueError("Duplicate feature")
    return validate_features(names)

def merge_disabled(*groups):
    return disabled_policy(tuple(n for g in groups for n in validate_features(g)))

def apply_policy(headers,features):
    return [(k,v) for k,v in headers if k.lower()!=b"permissions-policy"]+[(b"permissions-policy",disabled_policy(features))]

def policy_features(headers):
    rows=[v for k,v in headers if k.lower()==b"permissions-policy"]
    if len(rows)!=1:raise ValueError("Expected one permissions policy")
    return parse_disabled_policy(rows[0])

def missing_features(headers,required):
    return tuple(sorted(set(validate_features(required))-set(policy_features(headers))))

def require_disabled(headers,required):
    headers=list(headers)
    if missing_features(headers,required):raise AssertionError("Missing disabled features")
    return headers

def policy_report(headers,required):
    headers=list(headers)
    features=policy_features(headers);missing=missing_features(headers,required)
    return {"disabled":features,"missing":missing,"satisfied":not missing}

class StrictPermissionsPolicy(PermissionsPolicy):
    def __init__(self,app,*,disabled):
        super().__init__(app,disabled=validate_features(disabled))
