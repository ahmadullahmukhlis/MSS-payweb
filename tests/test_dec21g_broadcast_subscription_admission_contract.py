from pyweb.broadcast_channel_pattern_policy import ChannelPolicy
from pyweb.broadcast_batch_channel_admission import channel_inventory, subscription_changes, authorized_subscription_changes, subscription_report, authorized_channel_union, authorized_channel_filter, revoke_denied_channels, require_subscription, subscription_capacity, subscribe_batch

def test_channel_inventory():
    policy=ChannelPolicy();policy.register('orders.{id}',lambda u,id:str(u)==id)
    assert channel_inventory(['orders.1'])==('orders.1',)


def test_subscription_changes():
    policy=ChannelPolicy();policy.register('orders.{id}',lambda u,id:str(u)==id)
    assert subscription_changes(['a'],['b'])=={'join':('b',),'leave':('a',),'keep':()}


def test_authorized_subscription_changes():
    policy=ChannelPolicy();policy.register('orders.{id}',lambda u,id:str(u)==id)
    assert authorized_subscription_changes(policy,1,[],['orders.1'])['join']==('orders.1',)


def test_subscription_report():
    policy=ChannelPolicy();policy.register('orders.{id}',lambda u,id:str(u)==id)
    assert subscription_report(policy,1,['orders.2'])['denied']==('orders.2',)


def test_authorized_channel_union():
    policy=ChannelPolicy();policy.register('orders.{id}',lambda u,id:str(u)==id)
    assert authorized_channel_union(policy,1,['orders.1'],['orders.1'])==('orders.1',)


def test_authorized_channel_filter():
    policy=ChannelPolicy();policy.register('orders.{id}',lambda u,id:str(u)==id)
    assert authorized_channel_filter(policy,1,['orders.1','orders.2'])==('orders.1',)


def test_revoke_denied_channels():
    policy=ChannelPolicy();policy.register('orders.{id}',lambda u,id:str(u)==id)
    assert revoke_denied_channels(policy,1,['orders.2'])['leave']==('orders.2',)


def test_require_subscription():
    policy=ChannelPolicy();policy.register('orders.{id}',lambda u,id:str(u)==id)
    assert require_subscription(policy,1,'orders.1',['orders.1'])=='orders.1'


def test_subscription_capacity():
    policy=ChannelPolicy();policy.register('orders.{id}',lambda u,id:str(u)==id)
    assert subscription_capacity(['a'],maximum=2)==1


def test_subscribe_batch():
    policy=ChannelPolicy();policy.register('orders.{id}',lambda u,id:str(u)==id)
    assert subscribe_batch(policy,1,['orders.1'],lambda c:None,lambda c:None)==('orders.1',)
