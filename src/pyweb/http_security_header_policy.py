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
