from pyweb.event_subscription_patterns import subscription_inventory, subscription_specificity, ordered_subscriptions, best_subscription, subscription_covers, subscription_overlap, subscription_redundancies, subscription_changes, subscription_route, dispatch_matching

def test_subscription_inventory():
    assert subscription_inventory(['order.*'])==('order.*',)


def test_subscription_specificity():
    assert subscription_specificity('order.*')==1


def test_ordered_subscriptions():
    assert ordered_subscriptions(['order.*','order.paid'],'order.paid')==('order.paid','order.*')


def test_best_subscription():
    assert best_subscription(['order.*'],'order.paid')=='order.*'


def test_subscription_covers():
    assert subscription_covers('order.*','order.paid')


def test_subscription_overlap():
    assert subscription_overlap('order.*','*.paid')


def test_subscription_redundancies():
    assert subscription_redundancies(['order.*','order.paid'])==('order.paid',)


def test_subscription_changes():
    assert subscription_changes([],['order.*'])['added']==('order.*',)


def test_subscription_route():
    assert subscription_route({'order.*':str},'order.paid')[0][0]=='order.*'


def test_dispatch_matching():
    assert dispatch_matching({'order.*':lambda v:v+1},'order.paid',1)==(('order.*',2),)
