from .mail_composition import _address
def _payload(sender,recipient,subject,body):
    for value in (sender,recipient,subject):
        if not isinstance(value,str) or not value or len(value)>512 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid mail header")
    try:
        _address(sender);_address(recipient)
    except Exception as exc:raise ValueError("Invalid mail address") from exc
    if not isinstance(body,str) or len(body)>262144 or len(body.encode("utf-8"))>262144:raise ValueError("Invalid body")
    return dict(sender=sender,recipient=recipient,subject=subject,body=body)

class QueuedMail:
    def __init__(self,queue,mailer,*,name="mail.deliver"):
        self.queue,self.mailer,self.name=queue,mailer,name
        queue.register(name,self.deliver)
    def deliver(self,payload):
        if not isinstance(payload,dict) or set(payload)!={"sender","recipient","subject","body"}:raise ValueError("Invalid mail envelope")
        data=_payload(**payload)
        return self.mailer.send(data["sender"],data["recipient"],data["subject"],data["body"])
    def send(self,sender,recipient,subject,body,*,session=None,delay=0):
        if type(delay) is not int or not 0<=delay<=86400*365:raise ValueError("Invalid mail delay")
        data=_payload(sender,recipient,subject,body)
        if delay:return self.queue.dispatch(self.name,data,session=session,delay=delay)
        return self.queue.dispatch(self.name,data,session=session)


    @staticmethod
    def validate_header(value):
        if not isinstance(value,str) or not 1<=len(value)<=512 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid mail header")
        return value

    def prepare(self,sender,recipient,subject,body):
        return _payload(sender,recipient,subject,body)

    def payload_size(self,payload):
        import json
        return len(json.dumps(self.prepare(**payload),ensure_ascii=False,separators=(",",":")).encode("utf-8"))

    def prepare_batch(self,entries,*,max_bytes=1048576):
        if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100 or type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid batch")
        result=[];total=0
        for e in entries:
            if not isinstance(e,dict) or set(e)!={"sender","recipient","subject","body"}:raise ValueError("Invalid mail entry")
            row=self.prepare(**e);total+=self.payload_size(row)
            if total>max_bytes:raise ValueError("Mail batch exceeds budget")
            result.append(row)
        return tuple(result)

    def send_checked(self,sender,recipient,subject,body,*,session=None):
        row=self.prepare(sender,recipient,subject,body)
        return self.queue.dispatch(self.name,row,session=session)

    def send_transactional(self,sender,recipient,subject,body,*,session):
        if not session.in_transaction():raise RuntimeError("Transaction required")
        return self.send_checked(sender,recipient,subject,body,session=session)

    def send_batch(self,entries,*,session,max_bytes=1048576):
        if not session.in_transaction():raise RuntimeError("Transaction required")
        rows=self.prepare_batch(entries,max_bytes=max_bytes)
        with session.begin_nested():
            return tuple(self.queue.dispatch(self.name,row,session=session) for row in rows)

    def batch_summary(self,entries,*,max_bytes=1048576):
        rows=self.prepare_batch(entries,max_bytes=max_bytes)
        return {"count":len(rows),"bytes":sum(self.payload_size(r) for r in rows)}

    def deliver_checked(self,payload):
        if not isinstance(payload,dict) or set(payload)!={"sender","recipient","subject","body"}:raise ValueError("Invalid mail payload")
        return self.deliver(self.prepare(**payload))

    def send_batch_report(self,entries,*,session,max_bytes=1048576):
        if not session.in_transaction():
            raise RuntimeError("Transaction required")
        rows=self.prepare_batch(entries,max_bytes=max_bytes)
        with session.begin_nested():
            results=tuple(self.queue.dispatch(self.name,row,session=session) for row in rows)
        return {"count":len(rows),"bytes":sum(self.payload_size(row) for row in rows),"results":results}

def validate_header(value):
    if not isinstance(value,str) or not 1<=len(value)<=512 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid mail header")
    return value

def validate_body(body,*,max_bytes=262144):
    if type(max_bytes) is not int or not 1<=max_bytes<=262144 or not isinstance(body,str) or len(body.encode())>max_bytes:raise ValueError("Invalid body")
    return body

def prepare_message(sender,recipient,subject,body,*,max_bytes=262144):
    validate_body(body,max_bytes=max_bytes)
    return _payload(sender,recipient,subject,body)

def message_bytes(message):
    import json
    return len(json.dumps(prepare_message(**message),ensure_ascii=False,separators=(",",":")).encode())

def prepare_batch(messages,*,max_items=100,max_total=1048576):
    from itertools import islice
    if type(max_items) is not int or not 1<=max_items<=1000 or type(max_total) is not int or not 1<=max_total<=16777216:raise ValueError("Invalid batch limits")
    rows=[];total=0
    for message in islice(messages,max_items+1):
        if len(rows)>=max_items:raise ValueError("Too many messages")
        row=prepare_message(**message);total+=message_bytes(row)
        if total>max_total:raise ValueError("Batch exceeds budget")
        rows.append(row)
    return tuple(rows)

def batch_report(messages,**limits):
    rows=prepare_batch(messages,**limits)
    return {"count":len(rows),"bytes":sum(message_bytes(row) for row in rows)}

def send_checked(mail,message,*,session=None):
    return mail.send(**prepare_message(**message),session=session)

def send_authorized(mail,message,*,actor,authorize,session=None):
    from .orm_tools import sync_call
    row=prepare_message(**message)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,row["sender"],row["recipient"]) is not True:raise PermissionError("Mail denied")
    return send_checked(mail,row,session=session)

def send_batch(mail,messages,*,session,actor,authorize,**limits):
    from .orm_tools import sync_call
    if not session.in_transaction():raise RuntimeError("Transaction required")
    rows=prepare_batch(messages,**limits)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,row["sender"],row["recipient"]) is not True for row in rows):raise PermissionError("Mail denied")
    with session.begin_nested():
        return tuple(send_checked(mail,row,session=session) for row in rows)

def deliver_checked(mail,payload):
    return mail.deliver(prepare_message(**payload))

def mail_schedule_entry(message,delay=0):
    if type(delay) is not int or not 0<=delay<=2592000:raise ValueError("Invalid delay")
    return {"message":prepare_message(**message),"delay":delay}

def mail_schedule_plan(entries,*,maximum=100,max_bytes=1048576):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100 or type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid budget")
    entries=tuple(islice(entries,maximum+1))
    if len(entries)>maximum:raise ValueError("Batch exceeds limit")
    result=[];total=0
    for entry in entries:
        if not isinstance(entry,dict) or set(entry)!={"message","delay"}:raise ValueError("Invalid entry")
        row=mail_schedule_entry(**entry);total+=message_bytes(row["message"])
        if total>max_bytes:raise ValueError("Batch exceeds budget")
        result.append(row)
    return tuple(result)

def mail_schedule_authorize(entries,actor,authorize):
    from .orm_tools import sync_call
    rows=mail_schedule_plan(entries)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,r["message"]["sender"],r["message"]["recipient"]) is not True for r in rows):raise PermissionError("Mail denied")
    return rows

def mail_schedule_digest(entries):
    import hashlib,json
    rows=mail_schedule_plan(entries)
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def mail_schedule_report(entries):
    rows=mail_schedule_plan(entries)
    return {"count":len(rows),"bytes":sum(message_bytes(r["message"]) for r in rows),"delayed":sum(r["delay"]>0 for r in rows),"digest":mail_schedule_digest(rows)}

def mail_schedule_dispatch(mail,entries,*,session,actor,authorize):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    rows=mail_schedule_authorize(entries,actor,authorize)
    with session.begin_nested():return tuple(mail.send(**r["message"],session=session,delay=r["delay"]) for r in rows)

def mail_schedule_confirmed(mail,entries,*,session,actor,authorize,expected):
    import hmac
    rows=mail_schedule_plan(entries)
    if not isinstance(expected,str) or len(expected)!=64 or not hmac.compare_digest(mail_schedule_digest(rows),expected):raise ValueError("Mail plan changed")
    return mail_schedule_dispatch(mail,rows,session=session,actor=actor,authorize=authorize)

def mail_schedule_transaction(db,mail,entries,*,actor,authorize):
    rows=mail_schedule_plan(entries)
    with db.transaction() as s:return mail_schedule_dispatch(mail,rows,session=s,actor=actor,authorize=authorize)

def mail_schedule_select(entries,recipients):
    rows=mail_schedule_plan(entries)
    if not isinstance(recipients,(tuple,list)) or len(recipients)>100 or any(not isinstance(v,str) for v in recipients):raise ValueError("Invalid recipients")
    return tuple(r for r in rows if r["message"]["recipient"] in recipients)

def mail_schedule_unique(entries):
    rows=mail_schedule_plan(entries)
    digests=set();result=[]
    for row in rows:
        digest=mail_schedule_digest([row])
        if digest not in digests:digests.add(digest);result.append(row)
    return tuple(result)
