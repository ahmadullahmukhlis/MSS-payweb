from threading import Lock
from email.message import EmailMessage
from email import policy
from email.parser import BytesParser

class MemoryTransport:
    def __init__(self,capacity=100):
        if type(capacity) is not int or not 1<=capacity<=10000: raise ValueError("Invalid capacity")
        self.capacity=capacity
        self._messages=[]
        self._lock=Lock()
    def send(self,message):
        if not isinstance(message,EmailMessage): raise TypeError("Expected EmailMessage")
        data=message.as_bytes(policy=policy.SMTP)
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
