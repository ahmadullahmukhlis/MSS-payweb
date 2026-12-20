from dataclasses import dataclass
import inspect
@dataclass(frozen=True)
class PasswordPolicy:
    min_length:int=15
    max_bytes:int=1024
    def __post_init__(self):
        if type(self.min_length) is not int or not 8<=self.min_length<=128 or type(self.max_bytes) is not int or not 512<=self.max_bytes<=4096: raise ValueError("Invalid password policy")
    def validate(self,password,*,blocklist=None):
        if blocklist is not None and (not callable(blocklist) or inspect.iscoroutinefunction(blocklist)): raise TypeError("Synchronous blocklist required")
        if not isinstance(password,str) or len(password)<self.min_length: raise ValueError("Password too short")
        if len(password)>self.max_bytes: raise ValueError("Password too long")
        try: encoded=password.encode("utf-8")
        except UnicodeError: raise ValueError("Invalid password encoding") from None
        if len(encoded)>self.max_bytes: raise ValueError("Password too long")
        if blocklist is not None:
            result=blocklist(password)
            if inspect.iscoroutine(result): result.close();raise TypeError("Synchronous blocklist required")
            if type(result) is not bool: raise TypeError("Blocklist must return a boolean")
            if result: raise ValueError("Choose a different password")
        return password

    def character_count(self,password):
        if not isinstance(password,str):raise ValueError("Expected password string")
        return len(password)

    def byte_count(self,password):
        if not isinstance(password,str):raise ValueError("Expected password string")
        try:return len(password.encode("utf-8"))
        except UnicodeError:raise ValueError("Invalid password encoding") from None

    def meets_minimum(self,password):
        return self.character_count(password)>=self.min_length

    def fits_byte_budget(self,password):
        return self.byte_count(password)<=self.max_bytes

    def policy_description(self):
        return {"minimum_characters":self.min_length,"maximum_utf8_bytes":self.max_bytes}

    def with_minimum(self,minimum):
        return PasswordPolicy(min_length=minimum,max_bytes=self.max_bytes)

    def with_byte_budget(self,maximum):
        return PasswordPolicy(min_length=self.min_length,max_bytes=maximum)

    def confirm(self,password,confirmation,*,blocklist=None):
        import hmac
        checked=self.validate(password,blocklist=blocklist)
        if not isinstance(confirmation,str):raise ValueError("Password confirmation mismatch")
        try:
            if not hmac.compare_digest(checked.encode("utf-8"),confirmation.encode("utf-8")):raise ValueError("Password confirmation mismatch")
        except UnicodeError:raise ValueError("Password confirmation mismatch") from None
        return checked

    def require_changed(self,password,*,matches_current,blocklist=None):
        if not callable(matches_current):raise TypeError("Current password checker required")
        checked=self.validate(password,blocklist=blocklist)
        from .orm_tools import sync_call
        result=sync_call(matches_current,checked)
        if result is not False:raise ValueError("Choose a different password")
        return checked

    def validate_with_checks(self,password,*,blocklist=None,checks=()):
        if not isinstance(checks,(list,tuple)) or len(checks)>20 or any(not callable(c) for c in checks):raise ValueError("Invalid password checks")
        checked=self.validate(password,blocklist=blocklist)
        from .orm_tools import sync_call
        if not all(sync_call(check,checked) is True for check in checks):raise ValueError("Password policy check failed")
        return checked
