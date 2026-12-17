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

    @staticmethod
    def validate_header(value):
        if not isinstance(value,str) or not 1<=len(value)<=512 or any(ord(c)<32 or ord(c)==127 for c in value):raise ValueError("Invalid mail header")
        return value

    def prepare(self,sender,recipient,subject,body):
        for v in (sender,recipient,subject):self.validate_header(v)
        if not isinstance(body,str) or len(body.encode("utf-8"))>262144:raise ValueError("Invalid body")
        return dict(sender=sender,recipient=recipient,subject=subject,body=body)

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
        return tuple(self.queue.dispatch(self.name,row,session=session) for row in rows)

    def batch_summary(self,entries,*,max_bytes=1048576):
        rows=self.prepare_batch(entries,max_bytes=max_bytes)
        return {"count":len(rows),"bytes":sum(self.payload_size(r) for r in rows)}

    def deliver_checked(self,payload):
        if not isinstance(payload,dict) or set(payload)!={"sender","recipient","subject","body"}:raise ValueError("Invalid mail payload")
        return self.deliver(self.prepare(**payload))

    def send_batch_report(self,entries,*,session,max_bytes=1048576):
        summary=self.batch_summary(entries,max_bytes=max_bytes)
        results=self.send_batch(entries,session=session,max_bytes=max_bytes)
        return {**summary,"results":results}
