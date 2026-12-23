from email.message import EmailMessage

def compose_message(sender,recipient,subject,text,*,html=None):
    for value in (sender,recipient,subject):
        if not isinstance(value,str) or not value or any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError("Invalid mail header")
    if not isinstance(text,str) or (html is not None and not isinstance(html,str)):
        raise TypeError("Expected text bodies")
    message=EmailMessage()
    message["From"]=sender
    message["To"]=recipient
    message["Subject"]=subject
    message.set_content(text)
    if html is not None: message.add_alternative(html,subtype="html")
    return message

def mail_address(value):
    from email.headerregistry import Address
    if not isinstance(value,str) or not value or len(value)>320 or any(ord(c)<32 or ord(c)==127 for c in value): raise ValueError("Invalid address")
    address=Address(addr_spec=value)
    if not address.username or not address.domain: raise ValueError("Invalid address")
    return address.addr_spec

def mail_recipient_list(values):
    if not isinstance(values,(tuple,list)) or not 1<=len(values)<=100: raise ValueError("Invalid recipients")
    result=tuple(mail_address(v) for v in values)
    if len(set(result))!=len(result): raise ValueError("Duplicate recipient")
    return result

def compose_recipients(sender,recipients,subject,text,*,html=None,cc=(),reply_to=None):
    to=mail_recipient_list(recipients); sender=mail_address(sender)
    message=compose_message(sender,", ".join(to),subject,text,html=html)
    if cc: message["Cc"]=", ".join(mail_recipient_list(cc))
    if reply_to is not None: message["Reply-To"]=mail_address(reply_to)
    return message

def mail_attachment_name(name):
    import re
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,149}",name) or name in (".",".."): raise ValueError("Invalid attachment name")
    return name

def mail_add_attachment(message,data,name,*,media_type='application/octet-stream',maximum=10485760):
    import re
    if not isinstance(message,EmailMessage) or not isinstance(data,bytes) or type(maximum) is not int or not 1<=maximum<=52428800 or len(data)>maximum: raise ValueError("Invalid attachment")
    if not isinstance(media_type,str) or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+",media_type): raise ValueError("Invalid media type")
    main,sub=media_type.split("/")
    if main.lower() in ("multipart","message"): raise ValueError("Unsupported attachment type")
    message.add_attachment(data,maintype=main,subtype=sub,filename=mail_attachment_name(name)); return message

def mail_attachment_inventory(message):
    if not isinstance(message,EmailMessage): raise TypeError("Expected email")
    return tuple({"name":p.get_filename(),"type":p.get_content_type(),"size":len(p.get_payload(decode=True) or b"")} for p in message.iter_attachments())

def mail_body_parts(message):
    if not isinstance(message,EmailMessage): raise TypeError("Expected email")
    result={}
    for kind in ("plain","html"):
        part=message.get_body(preferencelist=(kind,))
        if part is not None: result[kind]=part.get_content()
    return result

def mail_message_bytes(message,*,maximum=10485760):
    from email.policy import SMTP
    if not isinstance(message,EmailMessage) or type(maximum) is not int or not 1<=maximum<=104857600: raise ValueError("Invalid message budget")
    if message.get("Bcc") is not None: raise ValueError("Bcc must be envelope-only")
    raw=message.as_bytes(policy=SMTP)
    if len(raw)>maximum: raise ValueError("Mail exceeds byte budget")
    return raw

def mail_message_digest(message,**limits):
    import hashlib
    return hashlib.sha256(mail_message_bytes(message,**limits)).hexdigest()

def mail_attachment_total(message):
    return sum(row["size"] for row in mail_attachment_inventory(message))
