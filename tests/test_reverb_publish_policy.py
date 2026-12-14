import json,pytest
from pyweb.redis_broadcast import RedisBroadcast
from pyweb.reverb_publish_policy import ChannelPublisher

class Redis:
    def __init__(self):self.sent=[]
    def publish(self,key,raw):
        self.sent.append((key,json.loads(raw)));return 1

def test_policy_and_event_validation_before_send():
    redis=Redis()
    service=ChannelPublisher(RedisBroadcast(client=redis),lambda p,c,e:p==1 and c=="orders" and e=="updated")
    with pytest.raises(PermissionError):service.publish(2,"orders","updated",{})
    with pytest.raises(PermissionError):service.publish(1,"other","updated",{})
    with pytest.raises(ValueError):service.publish(1,"orders","bad event",{})
    with pytest.raises(ValueError):service.publish(1,"orders","updated",{"x":float("nan")})
    assert not redis.sent
    result=service.publish(1,"orders","updated",{"id":5})
    assert result["subscribers"]==1
    assert redis.sent[0][1]["payload"]=={"event":"updated","data":{"id":5}}
