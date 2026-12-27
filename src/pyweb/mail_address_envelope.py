from email.headerregistry import Address
from dataclasses import dataclass
from collections.abc import Mapping
from itertools import islice
from email.errors import HeaderParseError

def mailbox(value):
    if not isinstance(value,str) or not value or len(value)>254 or any(ord(c)<32 or ord(c)==127 for c in value):
        raise ValueError("Invalid mailbox")
    try:
        address=Address(addr_spec=value)
        rendered=address.addr_spec
        if not address.username or not address.domain or len(rendered.encode("utf-8"))>254:
            raise ValueError("Invalid mailbox")
    except (ValueError,HeaderParseError,UnicodeError):
        raise ValueError("Invalid mailbox") from None
    return rendered

def _bounded_addresses(values):
    if isinstance(values,(str,bytes,Mapping)):raise ValueError("Expected recipients")
    try:rows=tuple(islice(iter(values),101))
    except TypeError:raise ValueError("Expected recipients") from None
    if not rows or len(rows)>100:raise ValueError("Invalid recipient count")
    return rows

@dataclass(frozen=True)
class MailEnvelope:
    sender:str
    recipients:tuple
    def __post_init__(self):
        object.__setattr__(self,"sender",mailbox(self.sender))
        recipients=tuple(dict.fromkeys(mailbox(v) for v in _bounded_addresses(self.recipients)))
        object.__setattr__(self,"recipients",recipients)

    def with_sender(self,sender):
        return MailEnvelope(sender,self.recipients)

    def with_recipients(self,recipients):
        return MailEnvelope(self.sender,_bounded_addresses(recipients))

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
    return Address(username=address.username,domain=address.domain.lower()).addr_spec

def mailbox_domain(value):
    return Address(addr_spec=canonical_mailbox(value)).domain

def mail_domain_inventory(domains):
    from itertools import islice
    import re
    if isinstance(domains,(str,bytes,Mapping)): raise ValueError('Expected domains')
    rows=tuple(islice(domains,101))
    if not 1<=len(rows)<=100 or any(not isinstance(v,str) or len(v)>253 or any(not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',label) for label in v.split('.')) for v in rows): raise ValueError('Invalid domains')
    return tuple(dict.fromkeys(v.lower() for v in rows))

def envelope_recipient_groups(envelope):
    if not isinstance(envelope,MailEnvelope): raise TypeError('Expected envelope')
    result={}
    for v in envelope.recipients: result.setdefault(mailbox_domain(v),[]).append(v)
    return {k:tuple(v) for k,v in result.items()}

def envelope_require_domains(envelope,domains):
    allowed=set(mail_domain_inventory(domains));groups=envelope_recipient_groups(envelope)
    if not set(groups)<=allowed: raise PermissionError('Recipient domain denied')
    return envelope

def envelope_require_sender_domain(envelope,domains):
    if not isinstance(envelope,MailEnvelope): raise TypeError('Expected envelope')
    if mailbox_domain(envelope.sender) not in mail_domain_inventory(domains): raise PermissionError('Sender domain denied')
    return envelope

def envelope_domain_report(envelope,domains):
    allowed=set(mail_domain_inventory(domains));groups=envelope_recipient_groups(envelope)
    return {'domains':tuple(groups),'denied':tuple(k for k in groups if k not in allowed),'count':sum(map(len,groups.values()))}

def envelope_canonical(envelope):
    if not isinstance(envelope,MailEnvelope): raise TypeError('Expected envelope')
    return MailEnvelope(canonical_mailbox(envelope.sender),tuple(dict.fromkeys(canonical_mailbox(v) for v in envelope.recipients)))

def envelope_require_unique(envelope):
    row=envelope_canonical(envelope)
    if len(row.recipients)!=len(envelope.recipients): raise ValueError('Duplicate canonical recipients')
    return row

def envelope_authorized(envelope,*,actor,authorize,domains):
    from .orm_tools import sync_call
    row=envelope_require_domains(envelope_require_unique(envelope),domains)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,v) is not True for v in row.recipients): raise PermissionError('Envelope denied')
    return row


def canonical_idna_mailbox(value):
    address=Address(addr_spec=mailbox(value))
    try:
        domain=address.domain.encode("idna").decode("ascii").lower()
        result=Address(username=address.username,domain=domain).addr_spec
        if len(domain)>253 or len(result.encode("utf-8"))>254:raise ValueError("Invalid mailbox")
    except (UnicodeError,ValueError,HeaderParseError):
        raise ValueError("Invalid mailbox") from None
    return result

def idna_mailbox_domain(value):
    return Address(addr_spec=canonical_idna_mailbox(value)).domain

def envelope_idna_canonical(envelope):
    if not isinstance(envelope,MailEnvelope):raise TypeError("Expected envelope")
    return MailEnvelope(canonical_idna_mailbox(envelope.sender),tuple(canonical_idna_mailbox(v) for v in envelope.recipients))

def domain_policy(domains):
    from itertools import islice
    if isinstance(domains,(str,bytes,Mapping)):raise ValueError("Expected domains")
    rows=tuple(islice(domains,101))
    if not rows or len(rows)>100:raise ValueError("Invalid domain inventory")
    import re
    result=set()
    for domain in rows:
        if not isinstance(domain,str) or not domain or len(domain)>253:raise ValueError("Invalid domain")
        try:domain=domain.encode("idna").decode("ascii").lower()
        except UnicodeError:raise ValueError("Invalid domain") from None
        if len(domain)>253:raise ValueError("Invalid domain")
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*",domain):raise ValueError("Invalid domain")
        result.add(domain)
    return frozenset(result)

def envelope_domain_groups(envelope):
    result={}
    for address in envelope_idna_canonical(envelope).recipients:result.setdefault(idna_mailbox_domain(address),[]).append(address)
    return {k:tuple(v) for k,v in result.items()}

def envelope_require_idna_domains(envelope,allowed):
    allowed=domain_policy(allowed);result=envelope_idna_canonical(envelope)
    if not set(result.recipient_domains())<=allowed:raise PermissionError("Recipient domain denied")
    return result

def envelope_domain_batches(envelope,maximum=20):
    result=envelope_idna_canonical(envelope)
    if type(maximum) is not int or not 1<=maximum<=100:raise ValueError("Invalid batch size")
    return tuple(batch for rows in envelope_domain_groups(result).values() for batch in result.with_recipients(rows).split(maximum))

def envelope_sender_policy(envelope,allowed):
    result=envelope_idna_canonical(envelope)
    if idna_mailbox_domain(result.sender) not in domain_policy(allowed):raise PermissionError("Sender domain denied")
    return result

def envelope_delivery_report(envelope):
    result=envelope_idna_canonical(envelope)
    return {"recipient_count":result.recipient_count(),"domains":{k:len(v) for k,v in envelope_domain_groups(result).items()}}

def envelope_authorized_route(envelope,*,actor,authorize,allowed):
    from .orm_tools import sync_call
    result=envelope_require_idna_domains(envelope,allowed)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,v) is not True for v in result.recipients):raise PermissionError("Envelope denied")
    return result
