from pathlib import Path
from threading import RLock
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
import secrets,re,os,stat,hashlib


class FileTransport:
    def __init__(self,root,*,capacity=100,max_message_bytes=10485760):
        if type(capacity) is not int or not 1<=capacity<=10000 or type(max_message_bytes) is not int or not 1<=max_message_bytes<=67108864:raise ValueError('Invalid mailbox budget')
        self.root=Path(root).resolve(strict=True);info=self.root.stat()
        if not stat.S_ISDIR(info.st_mode) or info.st_mode&0o077:raise PermissionError('Private mailbox directory required')
        self.capacity=capacity;self.max_message_bytes=max_message_bytes;self._lock=RLock()

    def identities(self):
        with self._lock:
            rows=[]
            for path in self.root.iterdir():
                if re.fullmatch(r'[a-f0-9]{32}\.eml',path.name):
                    if path.is_symlink() or not path.is_file():raise ValueError('Unsafe mailbox entry')
                    rows.append(path.stem)
                    if len(rows)>self.capacity:raise OverflowError('Mailbox capacity exceeded')
            return tuple(sorted(rows))

    def path(self,identity):
        if not isinstance(identity,str) or not re.fullmatch(r'[a-f0-9]{32}',identity):raise ValueError('Invalid message ID')
        path=self.root/(identity+'.eml')
        if path.is_symlink():raise ValueError('Unsafe mailbox entry')
        return path

    def send(self,message):
        if not isinstance(message,EmailMessage):raise TypeError('EmailMessage required')
        raw=message.as_bytes(policy=policy.SMTP)
        if len(raw)>self.max_message_bytes:raise ValueError('Message exceeds budget')
        parsed=BytesParser(policy=policy.SMTP).parsebytes(raw)
        for header in ('Bcc','Resent-Bcc'):
            if header in parsed:del parsed[header]
        raw=parsed.as_bytes(policy=policy.SMTP)
        if len(raw)>self.max_message_bytes:raise ValueError('Message exceeds budget')
        with self._lock:
            if len(self.identities())>=self.capacity:raise OverflowError('Mailbox full')
            identity=secrets.token_hex(16);target=self.path(identity);fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            try:
                with os.fdopen(fd,'wb') as out:out.write(raw);out.flush();os.fsync(out.fileno())
            except BaseException:target.unlink(missing_ok=True);raise
            return identity

    def read(self,identity):
        with self._lock:
            path=self.path(identity)
            if not hasattr(os,'O_NOFOLLOW'):raise NotImplementedError('Safe mailbox reads require O_NOFOLLOW')
            fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            with os.fdopen(fd,'rb') as stream:
                info=os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_mode&0o077:raise PermissionError('Unsafe mailbox file')
                raw=stream.read(self.max_message_bytes+1)
            if len(raw)>self.max_message_bytes:raise ValueError('Message exceeds budget')
            return raw

    def get(self,identity):
        return BytesParser(policy=policy.default).parsebytes(self.read(identity))

    def metadata(self,identity):
        raw=self.read(identity);return {'id':identity,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

    def delete(self,identity):
        with self._lock:
            path=self.path(identity)
            try:path.unlink();return True
            except FileNotFoundError:return False

    def clear(self,*,confirmed=False):
        if confirmed is not True:raise PermissionError('Mailbox cleanup requires confirmation')
        with self._lock:return sum(self.delete(i) for i in self.identities())

    def report(self):
        with self._lock:
            rows=[self.metadata(i) for i in self.identities()]
            return {'count':len(rows),'bytes':sum(r['bytes'] for r in rows),'capacity':self.capacity}
