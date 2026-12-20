"""Prepare independent Mail objects before any caller-controlled transport action."""
from dataclasses import dataclass
from itertools import islice
from .mail_composition import Mail

@dataclass(frozen=True)
class MailItem:
    recipient: str
    subject: str
    body: str

def prepare_mail_batch(sender,items,*,maximum=100,maximum_bytes=1048576):
    if type(maximum) is not int or not 1<=maximum<=1000 or type(maximum_bytes) is not int or not 1<=maximum_bytes<=10485760:
        raise ValueError("Invalid mail batch policy")
    rows=list(islice(items,maximum+1))
    if len(rows)>maximum:
        raise ValueError("Mail batch limit exceeded")
    result=[]
    seen=set()
    used=0
    for item in rows:
        if not isinstance(item,MailItem) or any(not isinstance(v,str) for v in (item.recipient,item.subject,item.body)):
            raise ValueError("Invalid mail item")
        if not item.subject or len(item.subject)>512 or any(ord(c)<32 or ord(c)==127 for c in item.subject):
            raise ValueError("Invalid subject")
        used+=len(item.recipient.encode("utf-8"))+len(item.subject.encode("utf-8"))+len(item.body.encode("utf-8"))
        if used>maximum_bytes:
            raise ValueError("Mail batch byte budget exceeded")
        mail=Mail(sender,item.subject,item.body).to(item.recipient)
        key=tuple(mail.recipients())
        if key in seen:
            raise ValueError("Duplicate recipient")
        seen.add(key)
        result.append(mail)
    return tuple(result)
