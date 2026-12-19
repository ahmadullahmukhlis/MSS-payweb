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
        if not isinstance(media_type,str) or not re.fullmatch(r'[A-Za-z0-9!#main,sub=media_type.split('/',1)^_.+-]+/[A-Za-z0-9!#main,sub=media_type.split('/',1)^_.+-]+',media_type):raise ValueError('Invalid media type')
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
