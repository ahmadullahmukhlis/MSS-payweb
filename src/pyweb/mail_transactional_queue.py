class QueuedMail:
    def __init__(self,queue,mailer,*,name="mail.deliver"):
        self.queue,self.mailer,self.name=queue,mailer,name
        queue.register(name,self.deliver)
    def deliver(self,payload):
        return self.mailer.send(payload["sender"],payload["recipient"],payload["subject"],payload["body"])
    def send(self,sender,recipient,subject,body,*,session=None):
        for value in (sender,recipient,subject):
            if not isinstance(value,str) or not value or len(value)>512 or any(ord(c)<32 for c in value):raise ValueError("Invalid mail header")
        if not isinstance(body,str) or len(body.encode())>262144:raise ValueError("Invalid body")
        return self.queue.dispatch(self.name,dict(sender=sender,recipient=recipient,subject=subject,body=body),session=session)

def validate_header(value):
    if not isinstance(value,str) or not 1<=len(value)<=512 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid mail header")
    return value

def validate_body(body,*,max_bytes=262144):
    if type(max_bytes) is not int or not 1<=max_bytes<=262144 or not isinstance(body,str) or len(body.encode())>max_bytes:raise ValueError("Invalid body")
    return body

def prepare_message(sender,recipient,subject,body,*,max_bytes=262144):
    return {"sender":validate_header(sender),"recipient":validate_header(recipient),"subject":validate_header(subject),"body":validate_body(body,max_bytes=max_bytes)}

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
    row=prepare_message(**message)
    if actor is None or not callable(authorize) or authorize(actor,row["sender"],row["recipient"]) is not True:raise PermissionError("Mail denied")
    return send_checked(mail,row,session=session)

def send_batch(mail,messages,*,session,actor,authorize,**limits):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    rows=prepare_batch(messages,**limits)
    if actor is None or not callable(authorize) or any(authorize(actor,row["sender"],row["recipient"]) is not True for row in rows):raise PermissionError("Mail denied")
    return tuple(send_checked(mail,row,session=session) for row in rows)

def deliver_checked(mail,payload):
    return mail.deliver(prepare_message(**payload))
