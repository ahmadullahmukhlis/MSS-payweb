from dataclasses import dataclass

@dataclass(frozen=True)
class SecurityHeaderPolicy:
    frame_options: str = "DENY"
    referrer_policy: str = "no-referrer"
    hsts_seconds: int = 0
    def __post_init__(self):
        if self.frame_options not in ("DENY","SAMEORIGIN"): raise ValueError("Invalid frame policy")
        if self.referrer_policy not in ("no-referrer","same-origin","strict-origin","strict-origin-when-cross-origin"): raise ValueError("Invalid referrer policy")
        if type(self.hsts_seconds) is not int or not 0<=self.hsts_seconds<=63072000: raise ValueError("Invalid HSTS")
    def headers(self, *, secure=False):
        result={"X-Frame-Options":self.frame_options,"X-Content-Type-Options":"nosniff","Referrer-Policy":self.referrer_policy}
        if secure and self.hsts_seconds: result["Strict-Transport-Security"]=f"max-age={self.hsts_seconds}"
        return result

    def with_hsts(self,seconds):
        from dataclasses import replace
        return replace(self,hsts_seconds=seconds)

    def with_frame_options(self,value):
        from dataclasses import replace
        return replace(self,frame_options=value)

    def with_referrer_policy(self,value):
        from dataclasses import replace
        return replace(self,referrer_policy=value)

    def as_dict(self):
        return {"frame_options":self.frame_options,"referrer_policy":self.referrer_policy,"hsts_seconds":self.hsts_seconds}

    @classmethod
    def from_dict(cls,row):
        if not isinstance(row,dict) or set(row)!={"frame_options","referrer_policy","hsts_seconds"}: raise ValueError("Invalid policy document")
        return cls(**row)

    def apply(self,response,*,secure=False):
        if type(secure) is not bool: raise ValueError("Invalid secure flag")
        for k,v in self.headers(secure=secure).items(): response.headers[k]=v
        if (not secure or not self.hsts_seconds) and "Strict-Transport-Security" in response.headers: del response.headers["Strict-Transport-Security"]
        return response

    def audit(self,headers,*,secure=False):
        if type(secure) is not bool: raise ValueError("Invalid secure flag")
        actual={}
        for k,v in headers.items():actual.setdefault(k.lower(),[]).append(v)
        expected=self.headers(secure=secure)
        mismatched=[k for k,v in expected.items() if k.lower() in actual and actual[k.lower()]!=[v]]
        if "Strict-Transport-Security" not in expected and "strict-transport-security" in actual:
            mismatched.append("Strict-Transport-Security")
        return {"missing":tuple(k for k in expected if k.lower() not in actual),"mismatched":tuple(mismatched)}

    def require(self,headers,*,secure=False):
        report=self.audit(headers,secure=secure)
        if any(report.values()): raise ValueError("Security header contract failed")
        return True

def secure_header_message(message,policy,*,secure=False):
    if not isinstance(policy,SecurityHeaderPolicy) or type(secure) is not bool: raise ValueError("Invalid policy")
    if message.get("type")!="http.response.start": return message
    headers=policy.headers(secure=secure)
    names={k.lower().encode("ascii") for k in headers}|{b"strict-transport-security"}
    return {**message,"headers":[(k,v) for k,v in message.get("headers",[]) if k.lower() not in names]+[(k.lower().encode("ascii"),v.encode("ascii")) for k,v in headers.items()]}

def security_header_middleware(app,policy):
    if not callable(app) or not isinstance(policy,SecurityHeaderPolicy): raise TypeError("Invalid middleware")
    async def wrapped(scope,receive,send):
        if scope.get("type")!="http": return await app(scope,receive,send)
        async def secured(message): await send(secure_header_message(message,policy,secure=scope.get("scheme")=="https"))
        await app(scope,receive,secured)
    return wrapped
