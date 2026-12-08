import json
from .queue import Job

def inspect_job(queue,identity,*,actor,authorize,include_payload=False):
    if type(identity) is not int or identity<1:raise ValueError("Invalid job ID")
    with queue.db.transaction() as s:
        row=s.get(Job,identity)
        if row is None or authorize(actor,row) is not True:return None
        result={"id":row.id,"name":row.name,"state":row.state,"attempts":row.attempts,"available":row.available}
        if include_payload is True:result["payload"]=json.loads(row.payload)
        return result
