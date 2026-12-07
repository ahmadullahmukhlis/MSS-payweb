from unittest.mock import Mock
import pytest
from pyweb.cache_atomic import AtomicCache,LockUnavailable,PUT,GET,RELEASE,RENEW,FLUSH


def test_owner_checked_lock_and_context_cleanup():
    client=Mock()
    client.set.return_value=True
    client.eval.return_value=1
    cache=AtomicCache(client,namespace='app')
    lock=cache.lock('invoice',15)
    key,owner=client.set.call_args.args
    assert client.set.call_args.kwargs=={'nx':True,'ex':15}
    assert lock.renew(20)
    client.eval.assert_called_with(RENEW,1,key,owner,20)
    assert lock.release()
    client.eval.assert_called_with(RELEASE,1,key,owner)
    with pytest.raises(RuntimeError,match='failed'):
        with cache.hold('invoice'):
            raise RuntimeError('failed')
    assert client.eval.call_args.args[0]==RELEASE
    client.set.return_value=None
    with pytest.raises(LockUnavailable):
        with cache.hold('invoice'):pytest.fail('must not enter')


def test_tag_order_namespace_and_json():
    client=Mock()
    cache=AtomicCache(client,namespace='app')
    a=cache.tags('orders','users')
    b=cache.tags('users','orders','users')
    assert a._key('1')==b._key('1')
    assert a._key('1')!=AtomicCache(client,namespace='other').tags('orders','users')._key('1')
    a.put('1',{'ok':True},45)
    args=client.eval.call_args.args
    assert args[:2]==(PUT,3)
    assert args[5]=='{"ok":true}' and args[6]==45
    client.eval.return_value='null'
    assert b.get('1','missing') is None
    client.eval.assert_called_with(GET,3,a._key('1'),*a._tags)
    client.eval.return_value=None
    assert b.get('1','missing')=='missing'
    a.flush()
    assert client.eval.call_args.args[:4]==(FLUSH,2,*a._tags)


def test_reject_invalid_configuration_and_payload():
    client=Mock()
    cache=AtomicCache(client)
    for ttl in (0,-1,True,2592001):
        with pytest.raises(ValueError):cache.lock('x',ttl)
    with pytest.raises(ValueError):cache.tags()
    with pytest.raises(ValueError):cache.tags(*map(str,range(17)))
    with pytest.raises(ValueError):cache.tags('')
    with pytest.raises(ValueError):cache.tags('x').put('x',float('nan'))
    with pytest.raises(ValueError):cache.tags('x').put('x','x'*1048577)
    client.set.assert_not_called()
    client.eval.assert_not_called()
