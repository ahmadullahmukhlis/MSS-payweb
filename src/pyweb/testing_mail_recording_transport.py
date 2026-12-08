from dataclasses import dataclass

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
        if len(self.messages)>=self.limit:raise RuntimeError("Mail recording limit exceeded")
        self.messages.append(RecordedMail(sender,to,subject,body))
    def assert_sent(self,recipient,*,subject=None,count=1):
        matched=[m for m in self.messages if m.recipient==recipient and (subject is None or m.subject==subject)]
        if len(matched)!=count:raise AssertionError("Unexpected mail count")
        return tuple(matched)
    def reset(self):self.messages.clear()
