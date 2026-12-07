from unittest.mock import Mock
import pytest
from pyweb.redis_broadcast import RedisBroadcast


def setup():
    client=Mock()
    bus=RedisBroadcast(client=client,namespace='app_a')
    stream=client.pubsub.return_value
    return bus,client,stream


def test_publish_namespace_and_limits():
    bus,client,_=setup()
    client.publish.return_value=2
    assert bus.publish('orders.1',{'ready':True})==2
    client.publish.assert_called_once_with('pyweb:broadcast:app_a:orders.1','{"ready":true}')
    for name in ('*','a/b','','x y'):
        with pytest.raises(ValueError):bus.publish(name,{})
    with pytest.raises(ValueError):bus.publish('orders','x'*65536)
    with pytest.raises(ValueError):bus.publish('orders',float('nan'))
    assert client.publish.call_count==1


def test_subscribe_waits_for_ack_and_releases_connection():
    bus,client,stream=setup()
    key=bus.key('orders')
    stream.get_message.side_effect=[
        {'type':'subscribe','channel':key,'data':1},
        {'type':'message','channel':key,'data':'{"id":1}'},None]
    with bus.subscribe('orders') as sub:
        assert sub.receive()=={'payload':{'id':1}}
        assert sub.receive() is None
    stream.subscribe.assert_called_once_with(key)
    stream.close.assert_called_once_with()
    bus.close()
    client.close.assert_not_called()


def test_invalid_payload_and_cleanup():
    bus,_,stream=setup()
    key=bus.key('orders')
    stream.get_message.side_effect=[
        {'type':'subscribe','channel':key,'data':1},
        {'type':'message','channel':key,'data':'NaN'}]
    with pytest.raises(ValueError):
        with bus.subscribe('orders') as sub:sub.receive()
    stream.close.assert_called_once_with()


def test_config_validation():
    for namespace in ('a:b','*',''):
        with pytest.raises(ValueError):RedisBroadcast(client=Mock(),namespace=namespace)
    with pytest.raises(ValueError):RedisBroadcast()
    with pytest.raises(ValueError):RedisBroadcast('redis://localhost',client=Mock())
