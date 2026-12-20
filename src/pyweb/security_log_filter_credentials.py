import logging,re

_BEARER=re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_BASIC=re.compile(r"(?i)\bBasic\s+[A-Za-z0-9+/=]+")
_COOKIE=re.compile(r"(?im)(\b(?:Set-Cookie|Cookie)\s*:\s*)[^\r\n]*")

class CredentialFilter(logging.Filter):
    def __init__(self,name="",*,redact_basic=False,redact_cookies=False):
        super().__init__(name)
        if type(redact_basic) is not bool or type(redact_cookies) is not bool:raise ValueError("Invalid credential filter policy")
        self.redact_basic=redact_basic
        self.redact_cookies=redact_cookies
    def filter(self,record):
        if not super().filter(record):return False
        message=record.getMessage()
        message=_BEARER.sub("Bearer [REDACTED]",message)
        if self.redact_basic:message=_BASIC.sub("Basic [REDACTED]",message)
        if self.redact_cookies:message=_COOKIE.sub(lambda m:m.group(1)+"[REDACTED]",message)
        record.msg=message
        record.args=()
        return True
