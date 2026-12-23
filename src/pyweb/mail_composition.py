from email.message import EmailMessage
from email.headerregistry import Address
from email.utils import make_msgid
import mimetypes,re
import unicodedata
def _address(value):
    if not isinstance(value,str) or not 1<=len(value)<=512 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError('Invalid address')
    parsed=Address(addr_spec=value)
    if not parsed.domain or not parsed.username:raise ValueError('Invalid address')
    return str(parsed)
class Mail:
    def __init__(self,sender,subject,body='',*,max_attachment_bytes=20*1024*1024):
        if type(max_attachment_bytes) is not int or not 0<=max_attachment_bytes<=100*1024*1024:raise ValueError('Invalid attachment budget')
        self._attachment_bytes=0
        self._max_attachment_bytes=max_attachment_bytes
        self.message=EmailMessage()
        self.message['From']=_address(sender)
        self.message['Subject']=subject
        self.message.set_content(body)
        self._bcc=[]
    def _recipients(self,header,values):
        if len(values)>100:raise ValueError('Too many recipients')
        values=[_address(v) for v in values]
        if header in self.message:del self.message[header]
        self.message[header]=', '.join(values)
        return self
    def to(self,*values):return self._recipients('To',values)
    def cc(self,*values):return self._recipients('Cc',values)
    def bcc(self,*values):
        if len(values)>100:raise ValueError('Too many recipients')
        self._bcc=[_address(v) for v in values];return self
    def reply_to(self,value):return self._recipients('Reply-To',[value])
    def html(self,value):
        self.message.add_alternative(value,subtype='html');return self
    def attach(self,name,data,media_type=None):
        if not isinstance(data,bytes) or len(data)>10*1024*1024:raise ValueError('Invalid attachment')
        if not isinstance(name,str) or not 1<=len(name)<=200 or name in ('.','..') or any(c in '/\\' or unicodedata.category(c).startswith('C') for c in name):raise ValueError('Invalid filename')
        media_type=media_type or mimetypes.guess_type(name)[0] or 'application/octet-stream'
        if not isinstance(media_type,str) or not re.fullmatch(r'[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+',media_type):raise ValueError('Invalid media type')
        if self._attachment_bytes+len(data)>self._max_attachment_bytes:raise ValueError('Attachment budget exceeded')
        main,sub=media_type.split('/',1)
        self.message.add_attachment(data,maintype=main,subtype=sub,filename=name)
        self._attachment_bytes+=len(data)
        return self
    def message_id(self):
        if 'Message-ID' not in self.message:self.message['Message-ID']=make_msgid()
        return str(self.message['Message-ID'])
    def priority(self,value):
        if type(value) is not int or value not in (1,3,5):raise ValueError('Invalid priority')
        self.message.replace_header('X-Priority',str(value)) if 'X-Priority' in self.message else self.message.__setitem__('X-Priority',str(value))
        return self
    def recipients(self):
        return list(dict.fromkeys([a.addr_spec for h in ('To','Cc') if h in self.message for a in self.message[h].addresses]+self._bcc))
    def as_bytes(self):return self.message.as_bytes()
    def send(self,smtp):
        recipients=self.recipients()
        if not recipients:raise ValueError('Recipients required')
        self.message_id()
        return smtp.send_message(self.message,to_addrs=recipients)
    def preview(self):return {'subject':str(self.message['Subject']),'recipients':len(self.recipients()),'attachments':sum(1 for _ in self.message.iter_attachments())}


    def clear_recipients(self):
        for header in ("To","Cc","Bcc"):
            if header in self.message:del self.message[header]
        self._bcc=[]
        return self

    def envelope(self):
        return {"sender":self.message["From"].addresses[0].addr_spec,"recipients":self.recipients()}

    def attachment_names(self):
        return tuple(part.get_filename() for part in self.message.iter_attachments())

    def attachment_size(self):
        return sum(len(part.get_payload(decode=True) or b"") for part in self.message.iter_attachments())

    def enforce_attachment_budget(self,maximum):
        if type(maximum) is not int or maximum<0:raise ValueError("Invalid attachment budget")
        if self.attachment_size()>maximum:raise ValueError("Attachment budget exceeded")
        return self

    def plain_body(self):
        part=self.message.get_body(preferencelist=("plain",))
        return part.get_content() if part else None

    def html_body(self):
        part=self.message.get_body(preferencelist=("html",))
        return part.get_content() if part else None

    def unsubscribe(self,url):
        from urllib.parse import urlsplit
        if not isinstance(url,str) or any(c.isspace() or ord(c)<32 or c in "<>\\" for c in url):raise ValueError("Invalid unsubscribe URL")
        parsed=urlsplit(url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username is not None or parsed.password is not None:raise ValueError("Expected HTTPS unsubscribe URL")
        value="<"+url+">"
        if "List-Unsubscribe" in self.message:self.message.replace_header("List-Unsubscribe",value)
        else:self.message["List-Unsubscribe"]=value
        return self

    def one_click_unsubscribe(self,url):
        self.unsubscribe(url)
        header="List-Unsubscribe-Post"
        if header in self.message:self.message.replace_header(header,"List-Unsubscribe=One-Click")
        else:self.message[header]="List-Unsubscribe=One-Click"
        return self

    def in_reply_to(self,message_id):
        if not isinstance(message_id,str) or not re.fullmatch(r"<[^<>\s@]+@[^<>\s@]+>",message_id):raise ValueError("Invalid message ID")
        if "In-Reply-To" in self.message:self.message.replace_header("In-Reply-To",message_id)
        else:self.message["In-Reply-To"]=message_id
        return self


    def to_addresses(self):
        return tuple(a.addr_spec for a in self.message['To'].addresses) if 'To' in self.message else ()

    def cc_addresses(self):
        return tuple(a.addr_spec for a in self.message['Cc'].addresses) if 'Cc' in self.message else ()

    def bcc_addresses(self):
        return tuple(self._bcc)

    def add_to(self,*values):
        return self.to(*dict.fromkeys((*self.to_addresses(),*map(_address,values))))

    def add_cc(self,*values):
        return self.cc(*dict.fromkeys((*self.cc_addresses(),*map(_address,values))))

    def add_bcc(self,*values):
        return self.bcc(*dict.fromkeys((*self.bcc_addresses(),*map(_address,values))))

    def with_subject(self,value):
        if not isinstance(value,str) or len(value)>998 or any(ord(c)<32 or ord(c)==127 for c in value):
            raise ValueError('Invalid subject')
        self.message.replace_header('Subject',value)
        return self

    def with_date(self,value):
        from datetime import datetime
        from email.utils import format_datetime
        if not isinstance(value,datetime) or value.utcoffset() is None: raise ValueError('Expected aware date')
        formatted=format_datetime(value)
        if 'Date' in self.message: self.message.replace_header('Date',formatted)
        else: self.message['Date']=formatted
        return self

    def references(self,*message_ids):
        if not 1<=len(message_ids)<=20 or any(not isinstance(v,str) or len(v)>254 or not re.fullmatch(r"<[^<>\s@]+@[^<>\s@]+>",v) for v in message_ids):
            raise ValueError('Invalid message references')
        value=' '.join(dict.fromkeys(message_ids))
        if 'References' in self.message: self.message.replace_header('References',value)
        else: self.message['References']=value
        return self

    def attachment_inventory(self):
        return tuple({'filename':part.get_filename(),'content_type':part.get_content_type(),
                      'bytes':len(part.get_payload(decode=True) or b'')}
                     for part in self.message.iter_attachments())

    def remove_to(self,*values):
        remove=set(map(_address,values)); remaining=tuple(v for v in self.to_addresses() if v not in remove)
        if remaining: return self.to(*remaining)
        return self.clear_to()

    def remove_cc(self,*values):
        remove=set(map(_address,values)); remaining=tuple(v for v in self.cc_addresses() if v not in remove)
        if remaining: return self.cc(*remaining)
        return self.clear_cc()

    def remove_bcc(self,*values):
        remove=set(map(_address,values))
        return self.bcc(*(v for v in self.bcc_addresses() if v not in remove))

    def clear_to(self):
        if 'To' in self.message: del self.message['To']
        return self

    def clear_cc(self):
        if 'Cc' in self.message: del self.message['Cc']
        return self

    def clear_bcc(self):
        self._bcc=[]
        return self

    def has_recipient(self,value):
        return _address(value) in self.recipients()

    def recipient_count(self):
        return len(self.recipients())

    def enforce_recipient_budget(self,maximum):
        if type(maximum) is not int or not 1<=maximum<=300: raise ValueError('Invalid recipient limit')
        if self.recipient_count()>maximum: raise ValueError('Recipient limit exceeded')
        return self

    def public_recipient_count(self):
        return len(set((*self.to_addresses(),*self.cc_addresses())))

    def sender_address(self):
        return self.message["From"].addresses[0].addr_spec

    def reply_to_addresses(self):
        return tuple(a.addr_spec for a in self.message["Reply-To"].addresses) if "Reply-To" in self.message else ()

    def clone(self):
        from copy import deepcopy
        return deepcopy(self)

    def attachment_digests(self):
        import hashlib
        return tuple((p.get_filename(),hashlib.sha256(p.get_payload(decode=True) or b"").hexdigest()) for p in self.message.iter_attachments())

    def serialized_size(self):
        return len(self.as_bytes())

    def enforce_message_budget(self,maximum):
        if type(maximum) is not int or not 1<=maximum<=150*1024*1024: raise ValueError("Invalid message budget")
        if self.serialized_size()>maximum: raise ValueError("Message exceeds budget")
        return self

    def recipient_domains(self):
        return tuple(dict.fromkeys(address.rsplit("@",1)[1].casefold() for address in self.recipients()))

    def require_recipient_domains(self,domains):
        if not isinstance(domains,(list,tuple)) or not domains or any(not isinstance(d,str) or not d for d in domains): raise ValueError("Invalid domain policy")
        if not set(self.recipient_domains())<=set(d.casefold() for d in domains): raise ValueError("Recipient domain denied")
        return self

    def delivery_preflight(self,*,max_bytes=25000000,max_recipients=100):
        if not self.recipients(): raise ValueError("Recipients required")
        if "Bcc" in self.message: raise ValueError("Bcc must not be serialized")
        self.enforce_recipient_budget(max_recipients).enforce_message_budget(max_bytes)
        return {"recipients":self.recipient_count(),"bytes":self.serialized_size(),"attachments":len(self.attachment_inventory())}

    def clear_reply_to(self):
        if "Reply-To" in self.message: del self.message["Reply-To"]
        return self

    def embed_images(self, images, *, max_count=20, max_message_bytes=25000000):
        """Embed CID images in the HTML body, preserving the envelope."""
        from .mail_inline_images import with_inline_images, inline_inventory
        before = sum(r["bytes"] for r in inline_inventory(self.message))
        maximum = self._max_attachment_bytes - self._attachment_bytes + before
        candidate = with_inline_images(self.message, images, max_count=max_count,
                                       max_bytes=maximum, max_message_bytes=max_message_bytes)
        after = sum(r["bytes"] for r in inline_inventory(candidate))
        self.message = candidate
        self._attachment_bytes += after - before
        return self
