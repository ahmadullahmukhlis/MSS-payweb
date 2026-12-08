from dataclasses import dataclass

@dataclass(frozen=True)
class PasswordPolicy:
    min_length:int=15
    max_bytes:int=1024
    def __post_init__(self):
        if type(self.min_length) is not int or not 8<=self.min_length<=128 or type(self.max_bytes) is not int or not 512<=self.max_bytes<=4096:raise ValueError("Invalid password policy")
    def validate(self,password,*,blocklist=None):
        if not isinstance(password,str) or len(password)<self.min_length:raise ValueError("Password too short")
        try:encoded=password.encode("utf-8")
        except UnicodeError:raise ValueError("Invalid password encoding") from None
        if len(encoded)>self.max_bytes:raise ValueError("Password too long")
        if blocklist is not None and blocklist(password):raise ValueError("Choose a different password")
        return password
