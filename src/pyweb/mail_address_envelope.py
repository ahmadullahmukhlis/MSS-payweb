from email.headerregistry import Address
from dataclasses import dataclass

def mailbox(value):
    if not isinstance(value,str) or not value or len(value)>254 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid mailbox")
    address=Address(addr_spec=value)
    if not address.username or not address.domain: raise ValueError("Invalid mailbox")
    return address.addr_spec

@dataclass(frozen=True)
class MailEnvelope:
    sender:str
    recipients:tuple
    def __post_init__(self):
        object.__setattr__(self,"sender",mailbox(self.sender))
        if isinstance(self.recipients,str): raise ValueError("Expected recipients")
        recipients=tuple(dict.fromkeys(mailbox(v) for v in self.recipients))
        if not recipients or len(recipients)>100: raise ValueError("Invalid recipient count")
        object.__setattr__(self,"recipients",recipients)
