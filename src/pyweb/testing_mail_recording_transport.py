from dataclasses import dataclass
from itertools import islice

@dataclass(frozen=True)
class RecordedMail:
    sender:str
    recipient:str
    subject:str
    body:str

class RecordingMailer:
    def __init__(self,*,limit=100):
        if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid recording limit")
        self.limit=limit
        self.messages=[]
    def send(self,sender,to,subject,body):
        if not all(isinstance(v,str) for v in (sender,to,subject,body)):raise TypeError("Expected mail text fields")
        if len(self.messages)>=self.limit:raise RuntimeError("Mail recording limit exceeded")
        self.messages.append(RecordedMail(sender,to,subject,body))
    def snapshot(self):return tuple(self.messages)
    def assert_sent(self,recipient,*,subject=None,sender=None,body=None,count=1):
        if type(count) is not int or count<0:raise ValueError("Invalid mail count")
        matched=[m for m in self.messages if m.recipient==recipient and (subject is None or m.subject==subject) and (sender is None or m.sender==sender) and (body is None or m.body==body)]
        if len(matched)!=count:raise AssertionError("Unexpected mail count")
        return tuple(matched)
    def assert_sequence(self,expected):
        rows=tuple(islice(expected,self.limit+1))
        if len(rows)>self.limit or any(not isinstance(row,RecordedMail) for row in rows):raise ValueError("Invalid mail sequence")
        if self.snapshot()!=rows:raise AssertionError("Unexpected mail sequence")
    def reset(self):self.messages.clear()
