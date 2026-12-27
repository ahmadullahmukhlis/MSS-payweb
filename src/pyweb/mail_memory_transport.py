from threading import Lock
from email.message import EmailMessage
from email import policy
from email.parser import BytesParser

class MemoryTransport:
    def __init__(self,capacity=100,*,max_message_bytes=10485760,max_total_bytes=None):
        if type(max_message_bytes) is not int or max_message_bytes<1:raise ValueError('Invalid message budget')
        self.max_message_bytes=max_message_bytes
        if max_total_bytes is not None and (type(max_total_bytes) is not int or not 1<=max_total_bytes<=2**40):
            raise ValueError("Invalid mailbox byte budget")
        self.max_total_bytes=max_total_bytes
        if type(capacity) is not int or not 1<=capacity<=10000: raise ValueError("Invalid capacity")
        self.capacity=capacity
        self._messages=[]
        self._lock=Lock()
    def send(self,message):
        if not isinstance(message,EmailMessage): raise TypeError("Expected EmailMessage")
        data=message.as_bytes(policy=policy.SMTP)
        if len(data)>self.max_message_bytes:raise ValueError('Message exceeds budget')
        with self._lock:
            if len(self._messages)>=self.capacity: raise OverflowError("Mailbox full")
            self._require_capacity(1,len(data))
            self._messages.append(data)
    def messages(self):
        with self._lock: snapshot=tuple(self._messages)
        return tuple(BytesParser(policy=policy.default).parsebytes(data) for data in snapshot)
    def clear(self):
        with self._lock: self._messages.clear()
    def __len__(self):
        with self._lock: return len(self._messages)

    def drain(self):
        with self._lock:
            snapshot=tuple(self._messages)
            self._messages.clear()
        return tuple(BytesParser(policy=policy.default).parsebytes(data) for data in snapshot)

    def subjects(self):
        return tuple(str(m['Subject'] or '') for m in self.messages())

    def matching_subject(self,subject):
        return tuple(m for m in self.messages() if str(m['Subject'] or '')==subject)

    def to_addresses(self):
        return tuple(a.addr_spec for m in self.messages() if m['To'] for a in m['To'].addresses)

    def assert_sent_to(self,address):
        if address not in self.to_addresses(): raise AssertionError('Recipient not found')

    def assert_not_sent_to(self,address):
        if address in self.to_addresses(): raise AssertionError('Unexpected recipient')

    def assert_count(self,count):
        if type(count) is not int or count<0: raise ValueError('Invalid count')
        if len(self)!=count: raise AssertionError('Unexpected message count')

    def assert_subject(self,subject):
        if not self.matching_subject(subject): raise AssertionError('Subject not found')

    def first(self):
        return next(iter(self.messages()),None)

    def last(self):
        return next(iter(reversed(self.messages())),None)

    def remaining_capacity(self):
        return self.capacity-len(self)

    def matching_recipient(self,address):
        return tuple(m for m in self.messages() if any(a.addr_spec==address for h in ('To','Cc','Bcc') for value in m.get_all(h,[]) for a in value.addresses))

    def matching_sender(self,address):
        return tuple(m for m in self.messages() if any(a.addr_spec==address for value in m.get_all('From',[]) for a in value.addresses))

    def assert_subject_sequence(self,*subjects):
        if self.subjects()!=subjects: raise AssertionError('Unexpected subject sequence')

    def assert_body_contains(self,subject,text):
        if not isinstance(text,str): raise TypeError('Expected text')
        for m in self.matching_subject(subject):
            part=m.get_body(preferencelist=('plain',))
            if part is not None and text in part.get_content(): return
        raise AssertionError('Expected body text not found')

    def assert_attachment(self,subject,filename):
        if not any(part.get_filename()==filename for m in self.matching_subject(subject) for part in m.iter_attachments()): raise AssertionError('Expected attachment not found')

    def total_bytes(self):
        with self._lock: return sum(map(len,self._messages))

    def checkpoint(self):
        with self._lock: return len(self._messages)

    def since(self,index):
        with self._lock:
            if type(index) is not int or not 0<=index<=len(self._messages): raise ValueError('Invalid checkpoint')
            rows=tuple(self._messages[index:])
        return tuple(BytesParser(policy=policy.default).parsebytes(v) for v in rows)

    def assert_empty(self):
        self.assert_count(0)

    def report(self):
        with self._lock: return {'count':len(self._messages),'capacity':self.capacity,'bytes':sum(map(len,self._messages))}

    def send_many(self,messages):
        from itertools import islice
        rows=tuple(islice(messages,self.capacity+1))
        if len(rows)>self.capacity:
            raise OverflowError("Mailbox full")
        data=[];total=0
        for message in rows:
            if not isinstance(message,EmailMessage):
                raise TypeError("Expected EmailMessage")
            raw=message.as_bytes(policy=policy.SMTP)
            if len(raw)>self.max_message_bytes:
                raise ValueError("Message exceeds budget")
            total+=len(raw)
            if self.max_total_bytes is not None and total>self.max_total_bytes:
                raise OverflowError('Mailbox byte budget exceeded')
            data.append(raw)
        with self._lock:
            if len(self._messages)+len(data)>self.capacity:
                raise OverflowError("Mailbox full")
            self._require_capacity(len(data),total)
            self._messages.extend(data)
        return len(data)

    def message_at(self,index):
        if type(index) is not int or index<0:
            raise ValueError("Invalid message index")
        with self._lock:
            raw=self._messages[index]
        return BytesParser(policy=policy.default).parsebytes(raw)

    def message_ids(self):
        return tuple(str(m["Message-ID"]) for m in self.messages() if m["Message-ID"] is not None)

    def matching_message_id(self,identifier):
        return tuple(m for m in self.messages() if m["Message-ID"] is not None and str(m["Message-ID"])==identifier)

    def assert_unique_message_ids(self):
        messages=self.messages()
        ids=tuple(str(m["Message-ID"]) for m in messages if m["Message-ID"] is not None)
        if len(ids)!=len(messages) or len(set(ids))!=len(ids):
            raise AssertionError("Missing or duplicate Message-ID")

    def assert_sender(self,address):
        if not self.matching_sender(address):
            raise AssertionError("Sender not found")

    def assert_no_subject(self,subject):
        if self.matching_subject(subject):
            raise AssertionError("Unexpected subject")

    def attachment_inventory(self):
        return tuple(tuple(part.get_filename() for part in m.iter_attachments()) for m in self.messages())

    def pop_first(self):
        with self._lock:
            raw=self._messages.pop(0) if self._messages else None
        return BytesParser(policy=policy.default).parsebytes(raw) if raw is not None else None

    def assert_html_contains(self,subject,text):
        if not isinstance(text,str):
            raise TypeError("Expected text")
        for message in self.matching_subject(subject):
            part=message.get_body(preferencelist=("html",))
            if part is not None and text in part.get_content():
                return
        raise AssertionError("Expected HTML text not found")

    def mailbox_raw_snapshot(self):
        with self._lock: return tuple(self._messages)

    def mailbox_digest_inventory(self):
        import hashlib
        return tuple(hashlib.sha256(v).hexdigest() for v in self.mailbox_raw_snapshot())

    def mailbox_byte_sizes(self):
        return tuple(map(len,self.mailbox_raw_snapshot()))

    def mailbox_require_budget(self,maximum):
        if type(maximum) is not int or maximum<0: raise ValueError('Invalid byte budget')
        rows=self.mailbox_byte_sizes()
        if sum(rows)>maximum: raise AssertionError('Mailbox byte budget exceeded')
        return sum(rows)

    def mailbox_recipient_counts(self):
        from collections import Counter
        return dict(Counter(a.addr_spec for m in self.messages() for h in ('To','Cc','Bcc') for v in m.get_all(h,[]) for a in v.addresses))

    def mailbox_require_recipients(self,expected):
        if not isinstance(expected,dict) or len(expected)>1000 or any(not isinstance(k,str) or type(v) is not int or v<1 for k,v in expected.items()): raise ValueError('Invalid recipient contract')
        rows=self.mailbox_recipient_counts()
        if rows!=expected: raise AssertionError('Recipient inventory mismatch')
        return rows

    def mailbox_subject_counts(self):
        from collections import Counter
        return dict(Counter(self.subjects()))

    def mailbox_assert_no_bcc(self):
        if any(m.get_all('Bcc',[]) for m in self.messages()): raise AssertionError('Bcc header exposed')
        return True

    def mailbox_assert_content_type(self,subject,media_type):
        if not isinstance(media_type,str) or '/' not in media_type: raise ValueError('Invalid media type')
        if not any(part.get_content_type()==media_type for m in self.matching_subject(subject) for part in m.walk()): raise AssertionError('Expected media type absent')
        return True

    def mailbox_assert_digest_sequence(self,expected):
        if not isinstance(expected,(tuple,list)) or len(expected)>self.capacity: raise ValueError('Invalid digest sequence')
        actual=self.mailbox_digest_inventory()
        if actual!=tuple(expected): raise AssertionError('Message digest sequence mismatch')
        return actual


    def _require_capacity(self,count,byte_count):
        # Caller holds the mailbox lock.
        if len(self._messages)+count>self.capacity:
            raise OverflowError("Mailbox full")
        if self.max_total_bytes is not None and sum(map(len,self._messages))+byte_count>self.max_total_bytes:
            raise OverflowError("Mailbox byte budget exceeded")

    def capacity_report(self):
        with self._lock:
            used=sum(map(len,self._messages))
            return {"messages":len(self._messages),"remaining_messages":self.capacity-len(self._messages),
                    "bytes":used,"max_total_bytes":self.max_total_bytes,
                    "remaining_bytes":None if self.max_total_bytes is None else self.max_total_bytes-used}

    def drain_up_to(self,maximum,*,max_bytes):
        """Consume only a fitting FIFO prefix, never skip an oversized head."""
        if type(maximum) is not int or not 1<=maximum<=10000 or type(max_bytes) is not int or not 1<=max_bytes<=2**40:
            raise ValueError("Invalid drain budget")
        with self._lock:
            count=total=0
            for raw in self._messages[:maximum]:
                if total+len(raw)>max_bytes:
                    break
                total+=len(raw);count+=1
            rows=tuple(self._messages[:count])
            del self._messages[:count]
        return tuple(BytesParser(policy=policy.default).parsebytes(raw) for raw in rows)



    def window(self, start, stop=None):
        """Read a consistent mailbox slice without consuming messages."""
        with self._lock:
            stop = len(self._messages) if stop is None else stop
            if type(start) is not int or type(stop) is not int or not 0 <= start <= stop <= len(self._messages):
                raise ValueError("Invalid mailbox interval")
            rows = tuple(self._messages[start:stop])
        return tuple(BytesParser(policy=policy.default).parsebytes(raw) for raw in rows)

    def assert_window_subjects(self, start, stop, *subjects):
        actual = tuple(str(m["Subject"] or "") for m in self.window(start, stop))
        if actual != subjects:
            raise AssertionError("Unexpected mailbox subject sequence")

    def assert_window_recipients(self, start, stop, expected):
        from collections import Counter
        if not isinstance(expected, dict) or any(not isinstance(k, str) or type(v) is not int or v < 1 for k, v in expected.items()):
            raise ValueError("Invalid recipient inventory")
        actual = Counter(a.addr_spec for m in self.window(start, stop) for h in ("To", "Cc", "Bcc") for v in m.get_all(h, []) for a in v.addresses)
        if dict(actual) != expected:
            raise AssertionError("Unexpected mailbox recipients")

    def assert_window_matching(self, start, stop, predicate, count):
        from .orm_tools import sync_call
        if not callable(predicate) or type(count) is not int or count < 0:
            raise ValueError("Invalid matching assertion")
        matched = 0
        for message in self.window(start, stop):
            decision = sync_call(predicate, message)
            if type(decision) is not bool:
                raise TypeError("Expected boolean predicate")
            matched += decision
        if matched != count:
            raise AssertionError("Unexpected matching message count")

    def window_bytes(self, start, stop):
        with self._lock:
            if type(start) is not int or type(stop) is not int or not 0 <= start <= stop <= len(self._messages):
                raise ValueError("Invalid mailbox interval")
            return sum(len(raw) for raw in self._messages[start:stop])


def fake_message_header(message,name):
    if not isinstance(name,str) or not name or not name.isascii() or any(c.isspace() or c==":" for c in name):raise ValueError("Invalid header")
    return tuple(str(v) for v in message.get_all(name,[]))

def fake_with_header(transport,name,value):
    return tuple(m for m in transport.messages() if value in fake_message_header(m,name))

def fake_assert_header(transport,name,value):
    rows=fake_with_header(transport,name,value)
    if not rows:raise AssertionError("Expected header not found")
    return rows

def fake_assert_header_absent(transport,name):
    if any(fake_message_header(m,name) for m in transport.messages()):raise AssertionError("Unexpected header")

def fake_assert_recipient_count(transport,address,count):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    if len(transport.matching_recipient(address))!=count:raise AssertionError("Unexpected delivery count")

def fake_assert_attachment_bytes(transport,subject,filename,expected):
    if not isinstance(expected,bytes):raise TypeError("Expected bytes")
    if not any(p.get_filename()==filename and p.get_payload(decode=True)==expected for m in transport.matching_subject(subject) for p in m.iter_attachments()):raise AssertionError("Attachment mismatch")

def fake_assert_plain_body(transport,subject,expected):
    for m in transport.matching_subject(subject):
        part=m.get_body(preferencelist=("plain",))
        if part is not None and part.get_content()==expected:return
    raise AssertionError("Body mismatch")

def fake_assert_only_recipients(transport,expected):
    if not isinstance(expected,(tuple,list,set,frozenset)):raise ValueError("Invalid recipients")
    actual={a.addr_spec for m in transport.messages() for h in ("To","Cc","Bcc") for v in m.get_all(h,[]) for a in v.addresses}
    if actual!=set(expected):raise AssertionError("Recipient inventory mismatch")

def fake_assert_since_count(transport,checkpoint,count):
    if type(count) is not int or count<0:raise ValueError("Invalid count")
    if len(transport.since(checkpoint))!=count:raise AssertionError("Unexpected new messages")

def fake_assert_no_duplicate_recipient(transport):
    for m in transport.messages():
        values=[a.addr_spec for h in ("To","Cc","Bcc") for v in m.get_all(h,[]) for a in v.addresses]
        if len(values)!=len(set(values)):raise AssertionError("Duplicate recipient")


def fake_matching_messages(transport,predicate):
    """Select captured mail using an explicit synchronous boolean predicate."""
    from .orm_tools import sync_call
    if not isinstance(transport,MemoryTransport) or not callable(predicate):
        raise TypeError("Expected memory transport and predicate")
    result=[]
    for message in transport.messages():
        decision=sync_call(predicate,message)
        if type(decision) is not bool:raise TypeError("Expected boolean predicate")
        if decision:result.append(message)
    return tuple(result)


def fake_assert_matching_count(transport,predicate,count):
    if type(count) is not int or count<0:
        raise ValueError("Invalid count")
    rows=fake_matching_messages(transport,predicate)
    if len(rows)!=count:raise AssertionError("Unexpected matching mail count")
    return rows


def fake_assert_any_matching(transport,predicate):
    rows=fake_matching_messages(transport,predicate)
    if not rows:raise AssertionError("Matching mail absent")
    return rows


def fake_assert_none_matching(transport,predicate):
    return fake_assert_matching_count(transport,predicate,0)


def fake_assert_all_matching(transport,predicate):
    from .orm_tools import sync_call
    if not isinstance(transport,MemoryTransport) or not callable(predicate):
        raise TypeError("Expected memory transport and predicate")
    rows=transport.messages()
    if not rows:raise AssertionError("No captured mail")
    for message in rows:
        decision=sync_call(predicate,message)
        if type(decision) is not bool:raise TypeError("Expected boolean predicate")
        if not decision:raise AssertionError("Nonmatching mail found")
    return rows
