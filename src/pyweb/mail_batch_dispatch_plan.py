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

def mail_batch_byte_budget(items,*,maximum=100,maximum_bytes=1048576):
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=10485760: raise ValueError('Invalid byte budget')
    rows=mail_batch_items(items,maximum=maximum)
    if sum(map(mail_item_bytes,rows))>maximum_bytes: raise ValueError('Batch byte budget exceeded')
    return rows

def mail_batch_chunk_budget(items,*,maximum=100,maximum_bytes=1048576,chunk_size=100):
    if type(chunk_size) is not int or not 1<=chunk_size<=1000 or type(maximum_bytes) is not int or not 1<=maximum_bytes<=10485760: raise ValueError('Invalid chunk policy')
    rows=mail_batch_items(items,maximum=maximum);result=[];batch=[];size=0
    for row in rows:
        n=mail_item_bytes(row)
        if n>maximum_bytes: raise ValueError('Item exceeds byte budget')
        if batch and (len(batch)>=chunk_size or size+n>maximum_bytes): result.append(tuple(batch));batch=[];size=0
        batch.append(row);size+=n
    if batch: result.append(tuple(batch))
    return tuple(result)

def mail_batch_recipient_inventory(items,*,maximum=100):
    rows=mail_batch_require_unique(items,maximum=maximum)
    return tuple(v.recipient for v in rows)

def mail_batch_require_recipients(items,expected,*,maximum=100):
    rows=mail_batch_require_unique(items,maximum=maximum)
    if not isinstance(expected,(list,tuple)) or len(expected)>maximum or len(set(expected))!=len(expected) or set(expected)!={v.recipient for v in rows}: raise ValueError('Recipient inventory mismatch')
    return rows

def mail_batch_subject_counts(items,*,maximum=100):
    from collections import Counter
    return dict(Counter(v.subject for v in mail_batch_items(items,maximum=maximum)))

def mail_batch_admission_report(sender,items,*,maximum=100,maximum_bytes=1048576):
    rows=mail_batch_byte_budget(items,maximum=maximum,maximum_bytes=maximum_bytes);prepare_mail_batch(sender,rows,maximum=maximum,maximum_bytes=maximum_bytes)
    return {**mail_batch_report(rows,maximum=maximum),'remaining_bytes':maximum_bytes-sum(map(mail_item_bytes,rows))}

def mail_batch_prepare_chunks(sender,items,*,maximum=100,maximum_bytes=1048576,chunk_size=100):
    rows=mail_batch_require_unique(items,maximum=maximum);prepare_mail_batch(sender,rows,maximum=maximum,maximum_bytes=10485760)
    return tuple(prepare_mail_batch(sender,group,maximum=maximum,maximum_bytes=maximum_bytes) for group in mail_batch_chunk_budget(rows,maximum=maximum,maximum_bytes=maximum_bytes,chunk_size=chunk_size))

def mail_batch_dispatch_isolated(sender,items,send,*,actor,authorize,**limits):
    from .orm_tools import sync_call
    if not callable(send): raise TypeError('Expected sender')
    rows=mail_batch_authorized(sender,items,actor=actor,authorize=authorize,**limits);result=[]
    for i,row in enumerate(rows):
        try: value=sync_call(send,row)
        except Exception as exc: result.append({'index':i,'ok':False,'error_type':type(exc).__name__})
        else: result.append({'index':i,'ok':True,'value':value})
    return tuple(result)

def mail_batch_dispatch_report(outcomes):
    if not isinstance(outcomes,(list,tuple)) or len(outcomes)>1000 or any(not isinstance(v,dict) or type(v.get('index')) is not int or v['index']!=i or type(v.get('ok')) is not bool for i,v in enumerate(outcomes)): raise ValueError('Invalid outcomes')
    return {'count':len(outcomes),'succeeded':sum(v['ok'] for v in outcomes),'failed':tuple(v['index'] for v in outcomes if not v['ok'])}

def mail_batch_require_dispatch(outcomes):
    row=mail_batch_dispatch_report(outcomes)
    if row['failed']: raise RuntimeError('Mail dispatch incomplete')
    return row
