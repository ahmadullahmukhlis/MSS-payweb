from pyweb.broadcast_channel_pattern_policy import ChannelPolicy

def test_policy():
    policy=ChannelPolicy()
    policy.register("orders.{id}",lambda user,id:user==id)
    assert policy("42","orders.42")
    assert not policy("41","orders.42")
    assert not policy(None,"orders.42")
    policy.register("orders.42",lambda user:True)
    assert not policy("42","orders.42")
