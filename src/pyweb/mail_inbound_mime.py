from email import policy
from email.parser import BytesParser
from email.message import EmailMessage
from email.utils import getaddresses
from pathlib import PurePath
from dataclasses import dataclass
import hashlib

@dataclass(frozen=True)
class Attachment:
    filename:str
    content_type:str
    data:bytes

def mime_message(raw,*,maximum=10485760):
    if type(maximum) is not int or not 1<=maximum<=33554432 or not isinstance(raw,bytes) or len(raw)>maximum:raise ValueError("Invalid message size")
    return BytesParser(policy=policy.default).parsebytes(raw)

def mime_parts(message,*,maximum=100):
    if not isinstance(message,EmailMessage) or type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid part budget")
    result=[]
    for part in message.walk():
        result.append(part)
        if len(result)>maximum:raise ValueError("MIME part budget exceeded")
    return tuple(result)

def header_values(message,name):
    if not isinstance(name,str) or not name or any(not(c.isascii() and (c.isalnum() or c=="-")) for c in name):raise ValueError("Invalid header name")
    return tuple(str(v) for v in message.get_all(name,[]))

def addresses(message,name):
    return tuple((label,address) for label,address in getaddresses(header_values(message,name)) if address)

def text_body(message,*,maximum=1048576):
    part=message.get_body(preferencelist=("plain",))
    if part is None:return None
    value=part.get_content()
    if not isinstance(value,str) or len(value.encode())>maximum:raise ValueError("Body exceeds budget")
    return value

def attachment_name(value):
    if not isinstance(value,str) or not value or len(value)>255 or any(c in value for c in "/\\:\x00") or value in (".","..") or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid attachment name")
    return value

def attachments(message,*,maximum=20,max_bytes=10485760):
    if type(maximum) is not int or not 1<=maximum<=100 or type(max_bytes) is not int or not 1<=max_bytes<=33554432:raise ValueError("Invalid attachment budget")
    result=[];total=0
    for part in mime_parts(message):
        if part.get_content_disposition()!="attachment":continue
        if part.is_multipart():raise ValueError("Multipart attachments unsupported")
        data=part.get_payload(decode=True)
        if not isinstance(data,bytes):raise ValueError("Invalid attachment")
        total+=len(data)
        if len(result)>=maximum or total>max_bytes:raise ValueError("Attachment budget exceeded")
        result.append(Attachment(attachment_name(part.get_filename()),part.get_content_type(),data))
    return tuple(result)

def attachment_manifest(message,**options):
    return tuple({"filename":a.filename,"type":a.content_type,"bytes":len(a.data),"sha256":hashlib.sha256(a.data).hexdigest()} for a in attachments(message,**options))

def publish_attachments(message,storage,*,prefix,**options):
    prefix=attachment_name(prefix)
    items=attachments(message,**options)
    if len({a.filename for a in items})!=len(items):raise ValueError("Duplicate attachment name")
    paths=[]
    for a in items:
        key=prefix+"/"+a.filename
        storage.put_stream(key,[a.data],max_bytes=len(a.data),overwrite=False)
        paths.append(key)
    return tuple(paths)

def message_summary(message,**options):
    return {"subject":header_values(message,"Subject"),"from":addresses(message,"From"),"to":addresses(message,"To"),"attachments":attachment_manifest(message,**options)}

def html_body(message,*,maximum=1048576):
    if type(maximum) is not int or not 1<=maximum<=33554432:raise ValueError("Invalid body budget")
    part=message.get_body(preferencelist=("html",))
    if part is None:return None
    value=part.get_content()
    if not isinstance(value,str) or len(value.encode())>maximum:raise ValueError("Body exceeds budget")
    return value

def unique_header(message,name):
    values=header_values(message,name)
    if len(values)>1:raise ValueError("Duplicate header")
    return values[0] if values else None

def attachment_by_name(message,name,**options):
    name=attachment_name(name)
    rows=tuple(a for a in attachments(message,**options) if a.filename==name)
    if len(rows)>1:raise ValueError("Duplicate attachment name")
    return rows[0] if rows else None

def require_attachment(message,name,**options):
    value=attachment_by_name(message,name,**options)
    if value is None:raise LookupError("Attachment missing")
    return value

def attachment_verify(message,name,digest,**options):
    import hmac,re
    if not isinstance(digest,str) or not re.fullmatch(r"[a-f0-9]{64}",digest):raise ValueError("Invalid digest")
    value=require_attachment(message,name,**options)
    return hmac.compare_digest(hashlib.sha256(value.data).hexdigest(),digest)
