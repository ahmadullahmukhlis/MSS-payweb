import re
_NAME=re.compile(r"[A-Za-z0-9_.:-]{1,160}")
def _validate(channels,channel,delivery_id,recipient,message):
    if not isinstance(channel,str) or channel not in channels or not isinstance(delivery_id,str) or not _NAME.fullmatch(delivery_id):raise ValueError("Invalid delivery")
    return {"channel":channel,"delivery_id":delivery_id,"recipient":recipient,"message":message}
class NotificationJobs:
    def __init__(self,queue,channels,*,name="notification.send"):
        self.queue,self.channels,self.name=queue,dict(channels),name
        if not 1<=len(self.channels)<=100 or any(not isinstance(k,str) or not _NAME.fullmatch(k) or not callable(v) for k,v in self.channels.items()):raise ValueError("Invalid channels")
        queue.register(name,self.deliver)
    def deliver(self,payload):
        if not isinstance(payload,dict) or set(payload)!={"channel","delivery_id","recipient","message"}:raise ValueError("Invalid delivery envelope")
        data=_validate(self.channels,**payload)
        return self.channels[data["channel"]](data["delivery_id"],data["recipient"],data["message"])
    def dispatch(self,channel,delivery_id,recipient,message,*,session=None,delay=0):
        if type(delay) is not int or not 0<=delay<=86400*365:raise ValueError("Invalid delivery delay")
        return self.queue.dispatch(self.name,_validate(self.channels,channel,delivery_id,recipient,message),delay=delay,session=session)
