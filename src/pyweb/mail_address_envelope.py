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

    def with_sender(self,sender):
        return MailEnvelope(sender,self.recipients)

    def with_recipients(self,recipients):
        from itertools import islice
        if isinstance(recipients,(str,bytes)): raise ValueError('Expected recipients')
        rows=tuple(islice(recipients,101))
        if len(rows)>100: raise ValueError('Recipient budget exceeded')
        return MailEnvelope(self.sender,rows)

    def add_recipients(self,*recipients):
        return self.with_recipients((*self.recipients,*recipients))

    def remove_recipients(self,*recipients):
        excluded={mailbox(v) for v in recipients}
        return self.with_recipients(v for v in self.recipients if v not in excluded)

    def recipient_count(self):
        return len(self.recipients)

    def has_recipient(self,recipient):
        return mailbox(recipient) in self.recipients

    def recipient_domains(self):
        return tuple(dict.fromkeys(Address(addr_spec=v).domain.lower() for v in self.recipients))

    def split(self,maximum):
        if type(maximum) is not int or not 1<=maximum<=100: raise ValueError('Invalid batch size')
        return tuple(self.with_recipients(self.recipients[i:i+maximum]) for i in range(0,len(self.recipients),maximum))

    def as_dict(self):
        return {'sender':self.sender,'recipients':list(self.recipients)}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={'sender','recipients'} or not isinstance(value['recipients'],(tuple,list)) or not 1<=len(value['recipients'])<=100: raise ValueError('Invalid envelope')
        return cls(value['sender'],value['recipients'])
