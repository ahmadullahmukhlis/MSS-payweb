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


def mail_recipient_counts(mailer):
    from collections import Counter
    if not isinstance(mailer,RecordingMailer): raise TypeError('Expected recorder')
    return dict(Counter(m.recipient for m in mailer.messages))


def mail_subject_counts(mailer):
    from collections import Counter
    if not isinstance(mailer,RecordingMailer): raise TypeError('Expected recorder')
    return dict(Counter(v.subject for v in mailer.messages))


def assert_mail_recipients(mailer,expected):
    if not isinstance(expected,(list,tuple)) or len(expected)>10000: raise ValueError('Invalid recipients')
    if set(mail_recipient_counts(mailer))!=set(expected): raise AssertionError('Unexpected recipients')
    return True


def assert_mail_sender(mailer,sender):
    if not isinstance(mailer,RecordingMailer) or not isinstance(sender,str): raise ValueError('Invalid sender')
    if any(v.sender!=sender for v in mailer.messages): raise AssertionError('Unexpected sender')
    return True


def assert_mail_body_contains(mailer,recipient,marker):
    if not isinstance(mailer,RecordingMailer) or not isinstance(marker,str) or not marker: raise ValueError('Invalid marker')
    if not any(v.recipient==recipient and marker in v.body for v in mailer.messages): raise AssertionError('Mail body assertion failed')
    return True


def assert_mail_no_duplicates(mailer):
    if not isinstance(mailer,RecordingMailer): raise TypeError('Expected recorder')
    rows=tuple((v.recipient,v.subject) for v in mailer.messages)
    if len(rows)!=len(set(rows)): raise AssertionError('Duplicate mail delivery')
    return True


def assert_mail_budget(mailer,*,maximum_messages=100,maximum_bytes=1048576):
    if not isinstance(mailer,RecordingMailer) or any(type(v) is not int or v<0 for v in (maximum_messages,maximum_bytes)): raise ValueError('Invalid mail budget')
    size=sum(len(v.body.encode()) for v in mailer.messages)
    if len(mailer.messages)>maximum_messages or size>maximum_bytes: raise AssertionError('Mail budget exceeded')
    return {'count':len(mailer.messages),'body_bytes':size}


def assert_mail_after(mailer,checkpoint,expected):
    if not isinstance(mailer,RecordingMailer) or type(checkpoint) is not int or not 0<=checkpoint<=len(mailer.messages): raise ValueError('Invalid checkpoint')
    if tuple((v.recipient,v.subject) for v in mailer.messages[checkpoint:])!=tuple(tuple(v) for v in expected): raise AssertionError('Unexpected mail sequence')
    return True


def mail_privacy_gate(mailer,forbidden,*,maximum_messages=100):
    assert_mail_budget(mailer,maximum_messages=maximum_messages)
    return assert_mail_excludes(mailer,forbidden)


def mail_delivery_summary(mailer):
    return {'messages':sum(mail_recipient_counts(mailer).values()),'recipient_count':len(mail_recipient_counts(mailer)),'subject_count':len(mail_subject_counts(mailer))}
