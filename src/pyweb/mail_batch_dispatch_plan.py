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


def mail_batch_items(items,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid budget')
    rows=tuple(islice(items,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,MailItem) for v in rows): raise ValueError('Invalid batch')
    return rows


def mail_item_bytes(item):
    if not isinstance(item,MailItem) or any(not isinstance(v,str) for v in (item.recipient,item.subject,item.body)): raise ValueError('Invalid mail item')
    return sum(len(v.encode()) for v in (item.recipient,item.subject,item.body))


def mail_batch_report(items,*,maximum=100):
    rows=mail_batch_items(items,maximum=maximum)
    return {'count':len(rows),'bytes':sum(map(mail_item_bytes,rows)),'recipient_count':len({v.recipient for v in rows})}


def mail_batch_split(items,size,*,maximum=1000):
    if type(size) is not int or not 1<=size<=1000: raise ValueError('Invalid batch size')
    rows=mail_batch_items(items,maximum=maximum)
    return tuple(rows[i:i+size] for i in range(0,len(rows),size))


def mail_batch_from_documents(documents,*,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000 or not isinstance(documents,(list,tuple)) or len(documents)>maximum or any(not isinstance(v,dict) or set(v)!={'recipient','subject','body'} for v in documents): raise ValueError('Invalid mail documents')
    rows=tuple(MailItem(**v) for v in documents)
    for v in rows: mail_item_bytes(v)
    return rows


def mail_batch_documents(items,*,maximum=100):
    return tuple({'recipient':v.recipient,'subject':v.subject,'body':v.body} for v in mail_batch_items(items,maximum=maximum))


def mail_batch_authorized(sender,items,*,actor,authorize,maximum=100,maximum_bytes=1048576):
    from .orm_tools import sync_call
    rows=mail_batch_items(items,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,v.recipient) is not True for v in rows): raise PermissionError('Mail batch denied')
    return prepare_mail_batch(sender,rows,maximum=maximum,maximum_bytes=maximum_bytes)


def mail_batch_render(records,render,*,maximum=100):
    from .orm_tools import sync_call
    if not callable(render) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid renderer')
    rows=tuple(islice(records,maximum+1))
    if len(rows)>maximum: raise ValueError('Batch exceeds budget')
    return mail_batch_items((sync_call(render,v) for v in rows),maximum=maximum)


def mail_batch_dispatch(sender,items,send,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    if not callable(send): raise TypeError('Expected sender callback')
    rows=mail_batch_authorized(sender,items,actor=actor,authorize=authorize,**limits)
    return tuple(sync_call(send,v) for v in rows)


def mail_batch_require_unique(items,*,maximum=100):
    rows=mail_batch_items(items,maximum=maximum)
    if len({v.recipient for v in rows})!=len(rows): raise ValueError('Duplicate recipient')
    return rows
