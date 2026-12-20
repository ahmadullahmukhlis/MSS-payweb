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

    def matching(self,*,sender=None,recipient=None,subject=None):
        return tuple(x for x in self.messages if (sender is None or x.sender==sender) and (recipient is None or x.recipient==recipient) and (subject is None or x.subject==subject))

    def count(self,**filters):
        return len(self.matching(**filters))

    def recipients(self):
        return tuple(dict.fromkeys(x.recipient for x in self.messages))

    def subjects(self,recipient=None):
        return tuple(x.subject for x in self.matching(recipient=recipient))

    def last(self,**filters):
        matches=self.matching(**filters)
        if not matches:raise AssertionError("No matching mail")
        return matches[-1]

    def assert_nothing_sent(self):
        if self.messages:raise AssertionError("Unexpected email")

    def assert_not_sent(self,recipient,*,subject=None):
        self.assert_sent(recipient,subject=subject,count=0)

    def assert_body(self,recipient,expected,*,subject=None):
        if not any(x.body==expected for x in self.matching(recipient=recipient,subject=subject)):raise AssertionError("Unexpected email body")

    def assert_sequence(self,*expected):
        if tuple((x.recipient,x.subject) for x in self.messages)!=expected:raise AssertionError("Unexpected mail sequence")

    def drain(self):
        result=tuple(self.messages)
        self.reset()
        return result
