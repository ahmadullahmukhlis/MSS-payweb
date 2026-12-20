"""Inspect recording transport messages without exposing message content on failure."""
from itertools import islice
from .testing_mail_recording_transport import RecordingMailer

def assert_mail_inventory(mailer,expected,*,exact=True,maximum=1000):
    if not isinstance(mailer,RecordingMailer) or type(exact) is not bool or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid mail assertion policy")
    rows=list(islice(expected,maximum+1))
    if len(rows)>maximum or any(not isinstance(r,(tuple,list)) or len(r)!=2 or any(not isinstance(v,str) for v in r) for r in rows):
        raise ValueError("Invalid expected inventory")
    actual=[(m.recipient,m.subject) for m in mailer.messages]
    if exact:
        ok=actual==[tuple(r) for r in rows]
    else:
        remaining=list(actual)
        ok=True
        for row in rows:
            try: remaining.remove(tuple(row))
            except ValueError:
                ok=False
                break
    if not ok:
        raise AssertionError("Unexpected mail inventory")
    return len(rows)

def assert_mail_excludes(mailer,forbidden,*,maximum=100):
    if not isinstance(mailer,RecordingMailer) or type(maximum) is not int or not 1<=maximum<=1000:
        raise ValueError("Invalid mail privacy policy")
    values=list(islice(forbidden,maximum+1))
    if len(values)>maximum or any(not isinstance(v,str) or not 1<=len(v)<=1024 for v in values):
        raise ValueError("Invalid forbidden text")
    for msg in mailer.messages:
        if any(v in field for v in values for field in (msg.sender,msg.recipient,msg.subject,msg.body)):
            raise AssertionError("Forbidden text present in recorded mail")
    return len(mailer.messages)
