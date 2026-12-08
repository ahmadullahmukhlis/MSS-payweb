import json

def checked_publish(publish,channel,event,payload,*,max_bytes=16384):
    if not callable(publish) or not isinstance(channel,str) or not channel or not isinstance(event,str) or not event:raise ValueError("Invalid publication")
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid byte limit")
    envelope={"event":event,"data":payload}
    raw=json.dumps(envelope,allow_nan=False,ensure_ascii=False,separators=(",",":")).encode()
    if len(raw)>max_bytes:raise ValueError("Broadcast payload exceeds limit")
    return publish(channel,json.loads(raw))
