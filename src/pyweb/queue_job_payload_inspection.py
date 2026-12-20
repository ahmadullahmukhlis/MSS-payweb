import json
from itertools import islice
from .queue import Job

def inspect_job(queue,identity,*,actor,authorize,include_payload=False,max_payload_bytes=65536,fields=None):
    if type(identity) is not int or not 1<=identity<2**63 or not callable(authorize) or type(include_payload) is not bool or type(max_payload_bytes) is not int or not 1<=max_payload_bytes<=1048576:raise ValueError("Invalid inspection policy")
    if fields is not None:
        if not include_payload or isinstance(fields,(str,bytes)):raise ValueError("Invalid projection")
        fields=tuple(islice(fields,101))
        if len(fields)>100 or any(not isinstance(n,str) or not 1<=len(n)<=200 for n in fields):raise ValueError("Invalid projection")
    with queue.db.transaction() as s:
        row=s.get(Job,identity)
        if row is None or authorize(actor,row) is not True:return None
        result={"id":row.id,"name":row.name,"state":row.state,"attempts":row.attempts,"available":row.available}
        if include_payload:
            if len(row.payload.encode("utf-8"))>max_payload_bytes:raise ValueError("Payload exceeds inspection budget")
            payload=json.loads(row.payload)
            if fields is not None:
                if not isinstance(payload,dict):raise ValueError("Expected object payload")
                payload={n:payload[n] for n in fields if n in payload}
            result["payload"]=payload
        return result
