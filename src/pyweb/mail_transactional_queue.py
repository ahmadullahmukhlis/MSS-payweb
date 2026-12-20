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
