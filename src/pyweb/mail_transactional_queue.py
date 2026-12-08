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
