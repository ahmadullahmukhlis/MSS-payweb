from pyweb import event_scoped_subscription as m
rows=[m.Subscription('a',lambda v:None,priority=1),m.Subscription('b',lambda v:None,once=True)]

def test_scoped_listener_policy():
    assert m.scoped_listener_policy(events=['a'])['events']==('a',)

def test_scoped_listener_violations():
    assert m.scoped_listener_violations(rows,m.scoped_listener_policy(events=['a']))==(1,)

def test_scoped_listener_require():
    assert m.scoped_listener_require(rows,m.scoped_listener_policy(events=['a','b']))==tuple(rows)

def test_scoped_listener_context():
    assert hasattr(m.scoped_listener_context(m.PriorityEvents(),rows,m.scoped_listener_policy(events=['a','b'])),'__enter__')

def test_scoped_listener_policy_run():
    assert m.scoped_listener_policy_run(m.PriorityEvents(),rows,m.scoped_listener_policy(events=['a','b']),lambda:2)==2

def test_scoped_listener_policy_report():
    assert m.scoped_listener_policy_report(rows,m.scoped_listener_policy(events=['a','b']))['ready']

def test_scoped_listener_policy_digest():
    assert len(m.scoped_listener_policy_digest(m.scoped_listener_policy(events=['a'])))==64

def test_scoped_listener_require_policy():
    assert m.scoped_listener_require_policy(m.scoped_listener_policy(events=['a']),m.scoped_listener_policy_digest(m.scoped_listener_policy(events=['a'])))['events']==('a',)

def test_scoped_listener_policy_restrict():
    assert m.scoped_listener_policy_restrict(m.scoped_listener_policy(events=['a','b']),m.scoped_listener_policy(events=['a']))['events']==('a',)

def test_scoped_listener_authorized_context():
    assert hasattr(m.scoped_listener_authorized_context(m.PriorityEvents(),rows,m.scoped_listener_policy(events=['a','b']),actor=1,authorize=lambda *v:True),'__enter__')
