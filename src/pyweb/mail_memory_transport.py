from threading import Lock
from email.message import EmailMessage
from email import policy
from email.parser import BytesParser

class MemoryTransport:
    def __init__(self,capacity=100,*,max_message_bytes=10485760):
        if type(max_message_bytes) is not int or max_message_bytes<1:raise ValueError('Invalid message budget')
        self.max_message_bytes=max_message_bytes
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
