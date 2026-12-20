from itertools import islice
import json
from pyweb.queue import Queue
from pyweb.queue_transactional_dispatch_batch import dispatch_batch

def enqueue_batch(queue,items,*,maximum=100,maximum_bytes=1048576):
    """Preflight all jobs, then dispatch them in one owned transaction."""
    if not isinstance(queue,Queue):raise TypeError("Queue required")
    if type(maximum) is not int or not 1<=maximum<=1000 or type(maximum_bytes) is not int or not 1<=maximum_bytes<=16777216 or isinstance(items,(str,bytes,dict)):
        raise ValueError("Invalid batch policy")
    values=list(islice(items,maximum+1))
    if len(values)>maximum:raise ValueError("Job budget exceeded")
    prepared=[];size=0
    for item in values:
        if not isinstance(item,(tuple,list)) or len(item)!=3:raise ValueError("Invalid job envelope")
        name,payload,delay=item
        if not isinstance(name,str) or name not in queue.handlers or type(delay) is not int or not 0<=delay<=365*86400:
            raise ValueError("Invalid job")
        raw=json.dumps(payload,allow_nan=False,ensure_ascii=True)
        count=len(raw.encode("utf-8"))
        size+=count
        if count>65536 or size>maximum_bytes:raise ValueError("Payload budget exceeded")
        prepared.append((name,json.loads(raw),delay))
    if not prepared:return []
    with queue.db.transaction() as session:
        session.connection()
        return dispatch_batch(queue,prepared,session=session,max_jobs=maximum)
