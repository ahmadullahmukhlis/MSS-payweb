"""Application-facing Redis publishing with explicit channel and event authorization."""
import json,re
from .redis_broadcast import RedisBroadcast,NAME,MAX_BYTES

class ChannelPublisher:
    def __init__(self,transport,authorize):
        if not isinstance(transport,RedisBroadcast) or not callable(authorize):
            raise TypeError("Redis broadcast and policy required")
        self.transport,self.authorize=transport,authorize

    def publish(self,principal,channel,event,data):
        if not isinstance(channel,str) or not NAME.fullmatch(channel):
            raise ValueError("Invalid channel")
        if not isinstance(event,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,119}",event):
            raise ValueError("Invalid event name")
        if principal is None or self.authorize(principal,channel,event) is not True:
            raise PermissionError("Publication denied")
        payload={"event":event,"data":data}
        raw=json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
        if len(raw)>MAX_BYTES-128:raise ValueError("Payload too large")
        return self.transport.publish(channel,payload)

def publication_payload(channel,event,data):
    if not isinstance(channel,str) or not NAME.fullmatch(channel) or not isinstance(event,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.:-]{0,119}',event):raise ValueError('Invalid publication')
    payload={'event':event,'data':data};raw=json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
    if len(raw)>MAX_BYTES-128:raise ValueError('Payload too large')
    return json.loads(raw)

def publication_size(channel,event,data):
    return len(json.dumps(publication_payload(channel,event,data),ensure_ascii=False,allow_nan=False,separators=(',',':')).encode())

def publication_batch(entries,*,maximum=100,max_bytes=1048576):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100 or type(max_bytes) is not int or not 1<=max_bytes<=10485760:raise ValueError('Invalid publication budget')
    rows=tuple(islice(entries,maximum+1))
    if not 1<=len(rows)<=maximum:raise ValueError('Invalid batch size')
    result=[];total=0
    for row in rows:
        if not isinstance(row,(tuple,list)) or len(row)!=3:raise ValueError('Invalid publication')
        channel,event,data=row;payload=publication_payload(channel,event,data);total+=publication_size(channel,event,data)
        if total>max_bytes:raise ValueError('Publication budget exceeded')
        result.append((channel,payload))
    return tuple(result)

def publication_channels(entries,**options):
    return tuple(dict.fromkeys(channel for channel,_ in publication_batch(entries,**options)))

def publication_authorize(publisher,principal,entries,**options):
    if not isinstance(publisher,ChannelPublisher):raise TypeError('Publisher required')
    rows=publication_batch(entries,**options)
    if principal is None or any(publisher.authorize(principal,channel,payload['event']) is not True for channel,payload in rows):raise PermissionError('Publication denied')
    return rows

def publish_batch(publisher,principal,entries,**options):
    rows=publication_authorize(publisher,principal,entries,**options)
    return tuple(publisher.publish(principal,channel,payload['event'],payload['data']) for channel,payload in rows)

def publish_channels(publisher,principal,channels,event,data,**options):
    from itertools import islice
    if isinstance(channels,(str,bytes)):raise ValueError('Expected channel inventory')
    rows=tuple(islice(channels,101))
    if not rows or len(rows)>100 or len(set(rows))!=len(rows):raise ValueError('Invalid channels')
    return publish_batch(publisher,principal,[(channel,event,data) for channel in rows],**options)

def publication_plan_report(entries,**options):
    rows=publication_batch(entries,**options)
    return {'count':len(rows),'channels':tuple(dict.fromkeys(c for c,_ in rows)),'bytes':sum(publication_size(c,v['event'],v['data']) for c,v in rows)}

def publish_batch_report(publisher,principal,entries,**options):
    rows=publication_authorize(publisher,principal,entries,**options);results=[]
    for channel,payload in rows:
        result=publisher.publish(principal,channel,payload['event'],payload['data']);results.append({'channel':channel,'event':payload['event'],'result':result})
    return {'published':len(results),'results':tuple(results)}

def publication_require_channel_budget(entries,maximum,**options):
    if type(maximum) is not int or not 1<=maximum<=100:raise ValueError('Invalid channel budget')
    rows=publication_batch(entries,**options)
    if len({c for c,_ in rows})>maximum:raise ValueError('Channel budget exceeded')
    return rows
