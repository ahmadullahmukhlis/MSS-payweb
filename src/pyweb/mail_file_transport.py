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


    def messages(self, *, maximum_bytes=67108864):
        """Return parsed messages in stable identity order with an aggregate byte limit."""
        if type(maximum_bytes) is not int or not 1 <= maximum_bytes <= 67108864:
            raise ValueError("Invalid mailbox read budget")
        with self._lock:
            total = 0
            rows = []
            for identity in self.identities():
                raw = self.read(identity)
                total += len(raw)
                if total > maximum_bytes:
                    raise ValueError("Mailbox read budget exceeded")
                rows.append((identity, BytesParser(policy=policy.default).parsebytes(raw)))
            return tuple(rows)

    def page(self, *, after=None, limit=50, maximum_bytes=10485760):
        """Page by stable message ID, not delivery time; concurrent inserts may be missed."""
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Invalid page size")
        if type(maximum_bytes) is not int or not 1 <= maximum_bytes <= 67108864:
            raise ValueError("Invalid mailbox read budget")
        if after is not None:
            self.path(after)
        with self._lock:
            ids = [identity for identity in self.identities()
                   if after is None or identity > after]
            rows = []
            total = 0
            for identity in ids[:limit]:
                row = self.metadata(identity)
                total += row["bytes"]
                if total > maximum_bytes:
                    raise ValueError("Mailbox read budget exceeded")
                rows.append(row)
            return {"items": tuple(rows),
                    "next": ids[limit - 1] if len(ids) > limit else None}

    def subjects(self, **options):
        return tuple(str(message.get("Subject", "")) for _, message in self.messages(**options))

    def matching_subject(self, subject, **options):
        if not isinstance(subject, str):
            raise TypeError("Expected subject")
        return tuple(identity for identity, message in self.messages(**options)
                     if str(message.get("Subject", "")) == subject)

    @staticmethod
    def _addresses(message, fields):
        from email.utils import getaddresses
        return tuple(address.casefold() for _, address in getaddresses(
            [str(value) for field in fields for value in message.get_all(field, [])]) if address)

    @staticmethod
    def _address_key(address):
        if not isinstance(address, str) or not address or any(c.isspace() for c in address):
            raise ValueError("Expected mailbox address")
        return address.casefold()

    def matching_recipient(self, address, **options):
        """Match visible To and Cc recipients; Bcc is deliberately not stored."""
        key = self._address_key(address)
        return tuple(identity for identity, message in self.messages(**options)
                     if key in self._addresses(message, ("To", "Cc")))

    def matching_sender(self, address, **options):
        key = self._address_key(address)
        return tuple(identity for identity, message in self.messages(**options)
                     if key in self._addresses(message, ("From",)))

    def matching_message_id(self, identifier, **options):
        if not isinstance(identifier, str) or not identifier:
            raise ValueError("Expected message identifier")
        return tuple(identity for identity, message in self.messages(**options)
                     if str(message.get("Message-ID", "")) == identifier)

    def attachment_inventory(self, **options):
        """Expose attachment metadata, without extracting files or returning payloads."""
        rows = []
        for identity, message in self.messages(**options):
            for part in message.walk():
                if part.is_multipart() or part.get_content_disposition() != "attachment":
                    continue
                raw = part.get_payload(decode=True)
                if raw is None:
                    raw = b""
                rows.append({"id": identity, "filename": part.get_filename(),
                             "content_type": part.get_content_type(), "bytes": len(raw),
                             "sha256": hashlib.sha256(raw).hexdigest()})
        return tuple(rows)

    def verify_digest(self, identity, expected):
        """Verify the persisted wire representation against a trusted SHA-256."""
        import hmac
        if not isinstance(expected, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", expected):
            raise ValueError("Invalid expected digest")
        return hmac.compare_digest(self.metadata(identity)["sha256"], expected.lower())

    def assert_sent_to(self, address, **options):
        """Fail a mail integration test when no persisted message matches."""
        if not self.matching_recipient(address, **options):
            raise AssertionError("Expected a message for recipient")
