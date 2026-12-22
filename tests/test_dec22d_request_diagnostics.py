from pyweb.request_diagnostics import *

def test_feature_1():
    from types import SimpleNamespace
    from contextlib import contextmanager
    rows=[{'route':'/items','status':200,'duration_ms':10,'queries':1,'incomplete':False},{'route':'/items','status':500,'duration_ms':20,'queries':2,'incomplete':False}]
    @contextmanager
    def tx():
        yield SimpleNamespace(scalars=lambda stmt:SimpleNamespace(all=lambda:[SimpleNamespace(**r) for r in rows]))
    db=SimpleNamespace(transaction=tx)
    assert diagnostic_window(1,2)==(1,2)

def test_feature_2():
    from types import SimpleNamespace
    from contextlib import contextmanager
    rows=[{'route':'/items','status':200,'duration_ms':10,'queries':1,'incomplete':False},{'route':'/items','status':500,'duration_ms':20,'queries':2,'incomplete':False}]
    @contextmanager
    def tx():
        yield SimpleNamespace(scalars=lambda stmt:SimpleNamespace(all=lambda:[SimpleNamespace(**r) for r in rows]))
    db=SimpleNamespace(transaction=tx)
    assert 'pyweb_request_entries' in str(diagnostic_window_statement(1,2))

def test_feature_3():
    from types import SimpleNamespace
    from contextlib import contextmanager
    rows=[{'route':'/items','status':200,'duration_ms':10,'queries':1,'incomplete':False},{'route':'/items','status':500,'duration_ms':20,'queries':2,'incomplete':False}]
    @contextmanager
    def tx():
        yield SimpleNamespace(scalars=lambda stmt:SimpleNamespace(all=lambda:[SimpleNamespace(**r) for r in rows]))
    db=SimpleNamespace(transaction=tx)
    assert diagnostic_window_rows(db,1,3)==tuple(rows)

def test_feature_4():
    from types import SimpleNamespace
    from contextlib import contextmanager
    rows=[{'route':'/items','status':200,'duration_ms':10,'queries':1,'incomplete':False},{'route':'/items','status':500,'duration_ms':20,'queries':2,'incomplete':False}]
    @contextmanager
    def tx():
        yield SimpleNamespace(scalars=lambda stmt:SimpleNamespace(all=lambda:[SimpleNamespace(**r) for r in rows]))
    db=SimpleNamespace(transaction=tx)
    assert diagnostic_counts(rows)=={'requests':2,'errors':1,'incomplete':0}

def test_feature_5():
    from types import SimpleNamespace
    from contextlib import contextmanager
    rows=[{'route':'/items','status':200,'duration_ms':10,'queries':1,'incomplete':False},{'route':'/items','status':500,'duration_ms':20,'queries':2,'incomplete':False}]
    @contextmanager
    def tx():
        yield SimpleNamespace(scalars=lambda stmt:SimpleNamespace(all=lambda:[SimpleNamespace(**r) for r in rows]))
    db=SimpleNamespace(transaction=tx)
    assert diagnostic_latency(rows)['p95_ms']==20

def test_feature_6():
    from types import SimpleNamespace
    from contextlib import contextmanager
    rows=[{'route':'/items','status':200,'duration_ms':10,'queries':1,'incomplete':False},{'route':'/items','status':500,'duration_ms':20,'queries':2,'incomplete':False}]
    @contextmanager
    def tx():
        yield SimpleNamespace(scalars=lambda stmt:SimpleNamespace(all=lambda:[SimpleNamespace(**r) for r in rows]))
    db=SimpleNamespace(transaction=tx)
    assert diagnostic_query_summary(rows)['total']==3

def test_feature_7():
    from types import SimpleNamespace
    from contextlib import contextmanager
    rows=[{'route':'/items','status':200,'duration_ms':10,'queries':1,'incomplete':False},{'route':'/items','status':500,'duration_ms':20,'queries':2,'incomplete':False}]
    @contextmanager
    def tx():
        yield SimpleNamespace(scalars=lambda stmt:SimpleNamespace(all=lambda:[SimpleNamespace(**r) for r in rows]))
    db=SimpleNamespace(transaction=tx)
    assert len(diagnostic_route_groups(rows)['/items'])==2

def test_feature_8():
    from types import SimpleNamespace
    from contextlib import contextmanager
    rows=[{'route':'/items','status':200,'duration_ms':10,'queries':1,'incomplete':False},{'route':'/items','status':500,'duration_ms':20,'queries':2,'incomplete':False}]
    @contextmanager
    def tx():
        yield SimpleNamespace(scalars=lambda stmt:SimpleNamespace(all=lambda:[SimpleNamespace(**r) for r in rows]))
    db=SimpleNamespace(transaction=tx)
    assert diagnostic_route_summary(rows)['/items']['errors']==1

def test_feature_9():
    from types import SimpleNamespace
    from contextlib import contextmanager
    rows=[{'route':'/items','status':200,'duration_ms':10,'queries':1,'incomplete':False},{'route':'/items','status':500,'duration_ms':20,'queries':2,'incomplete':False}]
    @contextmanager
    def tx():
        yield SimpleNamespace(scalars=lambda stmt:SimpleNamespace(all=lambda:[SimpleNamespace(**r) for r in rows]))
    db=SimpleNamespace(transaction=tx)
    assert diagnostic_slow_routes(rows,threshold_ms=20)==('/items',)

def test_feature_10():
    from types import SimpleNamespace
    from contextlib import contextmanager
    rows=[{'route':'/items','status':200,'duration_ms':10,'queries':1,'incomplete':False},{'route':'/items','status':500,'duration_ms':20,'queries':2,'incomplete':False}]
    @contextmanager
    def tx():
        yield SimpleNamespace(scalars=lambda stmt:SimpleNamespace(all=lambda:[SimpleNamespace(**r) for r in rows]))
    db=SimpleNamespace(transaction=tx)
    assert diagnostic_window_report(db,1,3)['requests']==2
