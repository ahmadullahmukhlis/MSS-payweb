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

def canonical_mailbox(value):
    address=Address(addr_spec=mailbox(value))
    return Address(username=address.username,domain=address.domain.encode("idna").decode("ascii").lower()).addr_spec

def mailbox_domain(value):
    return Address(addr_spec=canonical_mailbox(value)).domain

def envelope_canonical(envelope):
    return MailEnvelope(canonical_mailbox(envelope.sender),tuple(canonical_mailbox(v) for v in envelope.recipients))

def domain_policy(domains):
    from itertools import islice
    if isinstance(domains,(str,bytes)):raise ValueError("Expected domains")
    rows=tuple(islice(domains,101))
    if not rows or len(rows)>100:raise ValueError("Invalid domain inventory")
    import re
    result=set()
    for domain in rows:
        if not isinstance(domain,str) or not domain or len(domain)>253:raise ValueError("Invalid domain")
        domain=domain.encode("idna").decode("ascii").lower()
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*",domain):raise ValueError("Invalid domain")
        result.add(domain)
    return frozenset(result)

def envelope_domain_groups(envelope):
    result={}
    for address in envelope_canonical(envelope).recipients:result.setdefault(mailbox_domain(address),[]).append(address)
    return {k:tuple(v) for k,v in result.items()}

def envelope_require_domains(envelope,allowed):
    allowed=domain_policy(allowed);result=envelope_canonical(envelope)
    if not set(result.recipient_domains())<=allowed:raise PermissionError("Recipient domain denied")
    return result

def envelope_domain_batches(envelope,maximum=20):
    result=envelope_canonical(envelope)
    if type(maximum) is not int or not 1<=maximum<=100:raise ValueError("Invalid batch size")
    return tuple(batch for rows in envelope_domain_groups(result).values() for batch in result.with_recipients(rows).split(maximum))

def envelope_sender_policy(envelope,allowed):
    result=envelope_canonical(envelope)
    if mailbox_domain(result.sender) not in domain_policy(allowed):raise PermissionError("Sender domain denied")
    return result

def envelope_delivery_report(envelope):
    result=envelope_canonical(envelope)
    return {"recipient_count":result.recipient_count(),"domains":{k:len(v) for k,v in envelope_domain_groups(result).items()}}

def envelope_authorized_route(envelope,*,actor,authorize,allowed):
    from .orm_tools import sync_call
    result=envelope_require_domains(envelope,allowed)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,v) is not True for v in result.recipients):raise PermissionError("Envelope denied")
    return result
