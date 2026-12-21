from dataclasses import dataclass
from email.message import EmailMessage
@dataclass(frozen=True)
class Attachment:
    filename:str
    content:bytes
    media_type:str="application/octet-stream"
    def __post_init__(self):
        if not isinstance(self.filename,str) or not self.filename or len(self.filename)>255 or any(ord(c)<32 or ord(c)==127 or c in "/\\" for c in self.filename): raise ValueError("Invalid filename")
        if not isinstance(self.content,bytes): raise TypeError("Expected bytes")
        import re
        if not isinstance(self.media_type,str) or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",self.media_type): raise ValueError("Invalid media type")

def attach_files(message,attachments,*,maximum=10485760,count_limit=20):
    if not isinstance(message,EmailMessage) or type(maximum) is not int or maximum<0 or type(count_limit) is not int or count_limit<0: raise ValueError("Invalid attachment budget")
    rows=[]
    existing=tuple(message.iter_attachments())
    total=0
    for part in existing:
        data=part.get_payload(decode=True)
        if not isinstance(data,bytes):raise ValueError("Unsupported existing attachment")
        total+=len(data)
    if total>maximum or len(existing)>count_limit:raise ValueError("Attachment budget exceeded")
    for item in attachments:
        if not isinstance(item,Attachment): raise TypeError("Expected Attachment")
        total+=len(item.content)
        if total>maximum or len(existing)+len(rows)>=count_limit: raise ValueError("Attachment budget exceeded")
        rows.append(item)
    for item in rows:
        major,minor=item.media_type.split("/")
        message.add_attachment(item.content,maintype=major,subtype=minor,filename=item.filename)
    return message

def attachment_size(item):
    if not isinstance(item,Attachment): raise TypeError('Expected attachment')
    return len(item.content)

def attachment_digest(item):
    import hashlib
    attachment_size(item)
    return hashlib.sha256(item.content).hexdigest()

def attachment_metadata(item):
    return {'filename':item.filename,'media_type':item.media_type,'bytes':attachment_size(item),'sha256':attachment_digest(item)}

def attachment_inventory(message,*,count_limit=100,maximum=10485760):
    if not isinstance(message,EmailMessage) or type(count_limit) is not int or not 0<=count_limit<=1000 or type(maximum) is not int or maximum<0: raise ValueError('Invalid inventory policy')
    result=[];total=0
    for part in message.iter_attachments():
        raw=part.get_payload(decode=True)
        if len(result)>=count_limit or not isinstance(raw,bytes): raise ValueError('Invalid attachment inventory')
        total+=len(raw)
        if total>maximum: raise ValueError('Attachment budget exceeded')
        result.append(Attachment(part.get_filename(),raw,part.get_content_type()))
    return tuple(result)

def attachment_names(message,**limits):
    return tuple(item.filename for item in attachment_inventory(message,**limits))

def attachment_report(message,**limits):
    rows=attachment_inventory(message,**limits)
    return {'count':len(rows),'bytes':sum(attachment_size(v) for v in rows),'files':tuple(attachment_metadata(v) for v in rows)}

def require_unique_attachments(attachments,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid attachment count')
    rows=tuple(islice(attachments,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,Attachment) for v in rows) or len({v.filename for v in rows})!=len(rows): raise ValueError('Duplicate or invalid attachments')
    return rows

def attach_unique(message,attachments,*,maximum=10485760,count_limit=20):
    existing=attachment_inventory(message,count_limit=count_limit,maximum=maximum);rows=require_unique_attachments(attachments,maximum=max(1,count_limit))
    require_unique_attachments((*existing,*rows),maximum=max(1,count_limit))
    return attach_files(message,rows,maximum=maximum,count_limit=count_limit)

def attachment_by_name(message,name,**limits):
    rows=[v for v in attachment_inventory(message,**limits) if v.filename==name]
    if len(rows)!=1: raise LookupError('Expected one matching attachment')
    return rows[0]

def verify_attachment(item,expected_digest):
    import hmac,re
    if not isinstance(expected_digest,str) or not re.fullmatch(r'[a-f0-9]{64}',expected_digest): raise ValueError('Invalid digest')
    return hmac.compare_digest(attachment_digest(item),expected_digest)
