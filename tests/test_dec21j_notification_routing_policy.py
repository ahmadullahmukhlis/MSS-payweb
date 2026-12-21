
from pyweb.notification_channel_routing import channel_registry, channel_preferences, channel_registry_subset, channel_registry_merge, channel_policy_selection, channel_delivery_plan, channel_registry_changes, channel_fallback, channel_dispatch_authorized, channel_routing_rule

def test_channel_registry():
    a={'mail':lambda *v:True,'sms':lambda *v:True}
    assert channel_registry(a)==a


def test_channel_preferences():
    a={'mail':lambda *v:True,'sms':lambda *v:True}
    assert channel_preferences(['mail'],a,required=['mail'])==('mail',)


def test_channel_registry_subset():
    a={'mail':lambda *v:True,'sms':lambda *v:True}
    assert channel_registry_subset(a,['mail'])=={'mail':a['mail']}


def test_channel_registry_merge():
    a={'mail':lambda *v:True,'sms':lambda *v:True}
    assert channel_registry_merge(a,{})==a


def test_channel_policy_selection():
    a={'mail':lambda *v:True,'sms':lambda *v:True}
    assert channel_policy_selection(['mail'],a,actor=1,recipient=2,authorize=lambda *v:True)==('mail',)


def test_channel_delivery_plan():
    a={'mail':lambda *v:True,'sms':lambda *v:True}
    assert channel_delivery_plan(['mail','sms'],a,disabled=['sms'])['excluded']==('sms',)


def test_channel_registry_changes():
    a={'mail':lambda *v:True,'sms':lambda *v:True}
    assert channel_registry_changes({},a)['added']==('mail','sms')


def test_channel_fallback():
    a={'mail':lambda *v:True,'sms':lambda *v:True}
    assert channel_fallback(['mail','sms'],a,disabled=['mail'])=='sms'


def test_channel_dispatch_authorized():
    a={'mail':lambda *v:True,'sms':lambda *v:True}
    assert channel_dispatch_authorized(['mail'],a,2,{},actor=1,authorize=lambda *v:True)[0].accepted


def test_channel_routing_rule():
    a={'mail':lambda *v:True,'sms':lambda *v:True}
    assert channel_routing_rule(a,disabled=['sms'])(['mail','sms'])==('mail',)
