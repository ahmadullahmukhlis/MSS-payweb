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
