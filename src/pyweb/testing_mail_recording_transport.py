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
        if len(expected)==1 and not isinstance(expected[0],RecordedMail) and not (isinstance(expected[0],tuple) and len(expected[0])==2 and all(isinstance(v,str) for v in expected[0])):
            return assert_message_sequence(self,expected[0])
        if all(isinstance(row,RecordedMail) for row in expected):
            return assert_message_sequence(self,expected)
        return assert_recipient_sequence(self,expected)

    def drain(self):
        result=tuple(self.messages)
        self.reset()
        return result

def assert_message_sequence(mailer,expected):
    rows=tuple(islice(expected,mailer.limit+1))
    if len(rows)>mailer.limit or any(not isinstance(row,RecordedMail) for row in rows): raise ValueError("Invalid message sequence")
    if mailer.snapshot()!=rows: raise AssertionError("Unexpected mail sequence")
    return rows

def assert_recipient_sequence(mailer,expected):
    rows=tuple(islice(expected,mailer.limit+1))
    if len(rows)>mailer.limit or any(not isinstance(row,(tuple,list)) or len(row)!=2 or any(not isinstance(v,str) for v in row) for row in rows): raise ValueError("Invalid sequence")
    if tuple((m.recipient,m.subject) for m in mailer.snapshot())!=tuple(map(tuple,rows)): raise AssertionError("Unexpected recipient sequence")
    return rows

def mail_checkpoint(mailer):
    return len(mailer.snapshot())

def mail_since(mailer,checkpoint):
    rows=mailer.snapshot()
    if type(checkpoint) is not int or not 0<=checkpoint<=len(rows): raise ValueError("Invalid checkpoint")
    return rows[checkpoint:]

def mail_assert_count_since(mailer,checkpoint,count):
    if type(count) is not int or count<0: raise ValueError("Invalid count")
    rows=mail_since(mailer,checkpoint)
    if len(rows)!=count: raise AssertionError("Unexpected new mail count")
    return rows

def mail_assert_unique(mailer,*,by=('recipient','subject')):
    if not isinstance(by,(list,tuple)) or not by or len(set(by))!=len(by) or any(k not in ("sender","recipient","subject","body") for k in by): raise ValueError("Invalid fields")
    rows=tuple(tuple(getattr(m,k) for k in by) for m in mailer.snapshot())
    if len(set(rows))!=len(rows): raise AssertionError("Duplicate mail")
    return True

def mail_assert_body_contains(mailer,recipient,text):
    if not isinstance(text,str) or not text: raise ValueError("Expected text")
    rows=tuple(m for m in mailer.matching(recipient=recipient) if text in m.body)
    if not rows: raise AssertionError("Missing message body text")
    return rows

def mail_assert_no_body_text(mailer,text):
    if not isinstance(text,str) or not text: raise ValueError("Expected text")
    if any(text in m.body for m in mailer.snapshot()): raise AssertionError("Forbidden body text")
    return True

def mail_recipient_counts(mailer):
    from collections import Counter
    return dict(Counter(m.recipient for m in mailer.snapshot()))

def mail_capture_scope(mailer):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        start=mail_checkpoint(mailer);capture=[]
        try: yield capture
        finally: capture.extend(mail_since(mailer,start))
    return scope()
