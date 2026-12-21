from pyweb.broadcast_channel_pattern_policy import ChannelPolicy

from pyweb.broadcast_batch_channel_admission import subscription_plan, subscription_plan_size, subscription_apply, subscription_remove, subscription_replace, subscription_groups, subscription_reconcile, subscription_required, subscription_available, subscription_policy_report

def test_subscription_plan():
    p=ChannelPolicy();p.register('a',lambda u:True);p.register('b',lambda u:True)
    assert subscription_plan(p,1,['a'],['b'])['join']==('b',)


def test_subscription_plan_size():
    p=ChannelPolicy();p.register('a',lambda u:True);p.register('b',lambda u:True)
    assert subscription_plan_size({'join':['a'],'leave':[],'keep':[]})['join']==1


def test_subscription_apply():
    p=ChannelPolicy();p.register('a',lambda u:True);p.register('b',lambda u:True)
    assert subscription_apply(p,1,['a'],['b'],lambda v:None,lambda v:None)==('b',)


def test_subscription_remove():
    p=ChannelPolicy();p.register('a',lambda u:True);p.register('b',lambda u:True)
    assert subscription_remove(['a','b'],['a'])==('b',)


def test_subscription_replace():
    p=ChannelPolicy();p.register('a',lambda u:True);p.register('b',lambda u:True)
    assert subscription_replace(p,1,['a'],'a','b')==('b',)


def test_subscription_groups():
    p=ChannelPolicy();p.register('a',lambda u:True);p.register('b',lambda u:True)
    assert subscription_groups(p,1,{'x':['a']})=={'x':('a',)}


def test_subscription_reconcile():
    p=ChannelPolicy();p.register('a',lambda u:True);p.register('b',lambda u:True)
    assert subscription_reconcile(p,1,['a','c'],lambda v:None)==('a',)


def test_subscription_required():
    p=ChannelPolicy();p.register('a',lambda u:True);p.register('b',lambda u:True)
    assert subscription_required(p,1,['a'],['a'])==('a',)


def test_subscription_available():
    p=ChannelPolicy();p.register('a',lambda u:True);p.register('b',lambda u:True)
    assert subscription_available(p,1,['a'],['b'])==('b',)


def test_subscription_policy_report():
    p=ChannelPolicy();p.register('a',lambda u:True);p.register('b',lambda u:True)
    assert subscription_policy_report(p,1,['a'],['b','c'])['denied']==('c',)
