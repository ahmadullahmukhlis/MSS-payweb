from pyweb.queue_pending_handler_age import *

def test_feature_1():
    from types import SimpleNamespace
    from contextlib import contextmanager
    policy=handler_age_slo_policy({'a':10})
    rows=[{'name':'a','age_seconds':20,'ready_count':3},{'name':'b','age_seconds':5,'ready_count':1}]
    @contextmanager
    def tx():yield SimpleNamespace(execute=lambda stmt:[('a',80,3),('b',95,1)])
    queue=SimpleNamespace(db=SimpleNamespace(transaction=tx))
    assert handler_age_slo_policy({'a':10})['handlers']=={'a':10}

def test_feature_2():
    from types import SimpleNamespace
    from contextlib import contextmanager
    policy=handler_age_slo_policy({'a':10})
    rows=[{'name':'a','age_seconds':20,'ready_count':3},{'name':'b','age_seconds':5,'ready_count':1}]
    @contextmanager
    def tx():yield SimpleNamespace(execute=lambda stmt:[('a',80,3),('b',95,1)])
    queue=SimpleNamespace(db=SimpleNamespace(transaction=tx))
    assert handler_age_slo_threshold(policy,'b')==300

def test_feature_3():
    from types import SimpleNamespace
    from contextlib import contextmanager
    policy=handler_age_slo_policy({'a':10})
    rows=[{'name':'a','age_seconds':20,'ready_count':3},{'name':'b','age_seconds':5,'ready_count':1}]
    @contextmanager
    def tx():yield SimpleNamespace(execute=lambda stmt:[('a',80,3),('b',95,1)])
    queue=SimpleNamespace(db=SimpleNamespace(transaction=tx))
    assert handler_age_slo_entry(rows[0],policy)['breached']

def test_feature_4():
    from types import SimpleNamespace
    from contextlib import contextmanager
    policy=handler_age_slo_policy({'a':10})
    rows=[{'name':'a','age_seconds':20,'ready_count':3},{'name':'b','age_seconds':5,'ready_count':1}]
    @contextmanager
    def tx():yield SimpleNamespace(execute=lambda stmt:[('a',80,3),('b',95,1)])
    queue=SimpleNamespace(db=SimpleNamespace(transaction=tx))
    assert len(handler_age_slo_entries(rows,policy))==2

def test_feature_5():
    from types import SimpleNamespace
    from contextlib import contextmanager
    policy=handler_age_slo_policy({'a':10})
    rows=[{'name':'a','age_seconds':20,'ready_count':3},{'name':'b','age_seconds':5,'ready_count':1}]
    @contextmanager
    def tx():yield SimpleNamespace(execute=lambda stmt:[('a',80,3),('b',95,1)])
    queue=SimpleNamespace(db=SimpleNamespace(transaction=tx))
    assert handler_age_slo_breaches(rows,policy)[0]['name']=='a'

def test_feature_6():
    from types import SimpleNamespace
    from contextlib import contextmanager
    policy=handler_age_slo_policy({'a':10})
    rows=[{'name':'a','age_seconds':20,'ready_count':3},{'name':'b','age_seconds':5,'ready_count':1}]
    @contextmanager
    def tx():yield SimpleNamespace(execute=lambda stmt:[('a',80,3),('b',95,1)])
    queue=SimpleNamespace(db=SimpleNamespace(transaction=tx))
    assert handler_age_slo_summary(rows,policy)['ready_jobs_on_breached_handlers']==3

def test_feature_7():
    from types import SimpleNamespace
    from contextlib import contextmanager
    policy=handler_age_slo_policy({'a':10})
    rows=[{'name':'a','age_seconds':20,'ready_count':3},{'name':'b','age_seconds':5,'ready_count':1}]
    @contextmanager
    def tx():yield SimpleNamespace(execute=lambda stmt:[('a',80,3),('b',95,1)])
    queue=SimpleNamespace(db=SimpleNamespace(transaction=tx))
    assert not handler_age_slo_compliant(rows,policy)

def test_feature_8():
    from types import SimpleNamespace
    from contextlib import contextmanager
    policy=handler_age_slo_policy({'a':10})
    rows=[{'name':'a','age_seconds':20,'ready_count':3},{'name':'b','age_seconds':5,'ready_count':1}]
    @contextmanager
    def tx():yield SimpleNamespace(execute=lambda stmt:[('a',80,3),('b',95,1)])
    queue=SimpleNamespace(db=SimpleNamespace(transaction=tx))
    assert handler_age_slo_changes([],rows,policy)['new']==('a',)

def test_feature_9():
    from types import SimpleNamespace
    from contextlib import contextmanager
    policy=handler_age_slo_policy({'a':10})
    rows=[{'name':'a','age_seconds':20,'ready_count':3},{'name':'b','age_seconds':5,'ready_count':1}]
    @contextmanager
    def tx():yield SimpleNamespace(execute=lambda stmt:[('a',80,3),('b',95,1)])
    queue=SimpleNamespace(db=SimpleNamespace(transaction=tx))
    assert handler_age_slo_report(queue,policy,now=100)['summary']['breached']==1

def test_feature_10():
    from types import SimpleNamespace
    from contextlib import contextmanager
    policy=handler_age_slo_policy({'a':10})
    rows=[{'name':'a','age_seconds':20,'ready_count':3},{'name':'b','age_seconds':5,'ready_count':1}]
    @contextmanager
    def tx():yield SimpleNamespace(execute=lambda stmt:[('a',80,3),('b',95,1)])
    queue=SimpleNamespace(db=SimpleNamespace(transaction=tx))
    assert handler_age_slo_require([],policy)['breached']==0
