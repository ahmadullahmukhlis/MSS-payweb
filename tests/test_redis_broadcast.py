import json
from unittest.mock import Mock
import pytest
from pyweb.redis_broadcast import RedisBroadcast


def make(namespace='app'):
    client=Mock()
    client.publish.return_value=2
    bus=RedisBroadcast(namespace=namespace,client=client)
    return bus,client


def test_publish_namespaces_and_limits():
    bus,client=make('a:b')
    other=RedisBroadcast(namespace='a',client=client)
    assert bus.key('c')!=other.key('b:c')
    result=bus.publish('orders',{'id':1})
    key,raw=client.publish.call_args.args
    assert key==bus.key('orders')
    assert json.loads(raw)=={'id':result['id'],'payload':{'id':1}}
    assert result['subscribers']==2
    for channel in ('*','a/b','', 'a\n'):
        with pytest.raises(ValueError):bus.publish(channel,{})
    with pytest.raises(ValueError):bus.publish('orders','x'*65536)
    with pytest.raises(ValueError):bus.publish('orders',float('nan'))
    assert client.publish.call_count==1


def test_subscription_filters_and_closes():
    bus,client=make()
    key=bus.key('orders')
    pub=client.pubsub.return_value
    event={'id':'a'*32,'payload':{'ok':True}}
    pub.get_message.side_effect=[
        {'type':'subscribe','channel':key,'data':1},
        {'type':'message','channel':'foreign','data':json.dumps(event)},
        {'type':'message','channel':key,'data':'bad'},
        {'type':'message','channel':key,'data':'{"id":"'+('a'*32)+'","payload":NaN}'},
        {'type':'message','channel':key.encode(),'data':json.dumps(event).encode()},
        None]
    with bus.subscribe('orders') as subscription:
        assert subscription.receive()==None
        assert subscription.receive()==None
        assert subscription.receive()==None
        assert subscription.receive()==event
        assert subscription.receive(timeout=0) is None
    pub.close.assert_called_once()
    bus.close()
    client.close.assert_not_called()


def test_failed_ack_closes():
    bus,client=make()
    pub=client.pubsub.return_value
    pub.get_message.return_value=None
    with pytest.raises(TimeoutError):
        with bus.subscribe('orders',ready_timeout=0): pass
    pub.close.assert_called_once()


def test_reject_invalid_connection_configuration():
    for url in (None,'','https://example.org','unix:///tmp/redis.sock'):
        with pytest.raises(ValueError):RedisBroadcast(url)
    with pytest.raises(ValueError):RedisBroadcast('redis://localhost',client=Mock())
