from pyweb.auth_session_inventory import *

def test_feature_1():
    from types import SimpleNamespace as N
    from contextlib import nullcontext
    S=N(scalar=lambda q:3,execute=lambda q:N(one=lambda:(3,4)))
    A=N(db=N(transaction=lambda:nullcontext(S)))
    assert session_expiry_window(1,2)==(1,2)

def test_feature_2():
    from types import SimpleNamespace as N
    from contextlib import nullcontext
    S=N(scalar=lambda q:3,execute=lambda q:N(one=lambda:(3,4)))
    A=N(db=N(transaction=lambda:nullcontext(S)))
    assert session_expiry_window_count(A,1,1,2)==3

def test_feature_3():
    from types import SimpleNamespace as N
    from contextlib import nullcontext
    S=N(scalar=lambda q:3,execute=lambda q:N(one=lambda:(3,4)))
    A=N(db=N(transaction=lambda:nullcontext(S)))
    assert session_expiry_window_authorized(A,1,1,2,actor=1,authorize=lambda *_:True)==3

def test_feature_4():
    from types import SimpleNamespace as N
    from contextlib import nullcontext
    S=N(scalar=lambda q:3,execute=lambda q:N(one=lambda:(3,4)))
    A=N(db=N(transaction=lambda:nullcontext(S)))
    assert session_expiry_boundaries(0,[1,2])==(1,2)

def test_feature_5():
    from types import SimpleNamespace as N
    from contextlib import nullcontext
    S=N(scalar=lambda q:3,execute=lambda q:N(one=lambda:(3,4)))
    A=N(db=N(transaction=lambda:nullcontext(S)))
    assert session_expiry_distribution(A,1,0,[1,2])=={1:3,2:4}

def test_feature_6():
    from types import SimpleNamespace as N
    from contextlib import nullcontext
    S=N(scalar=lambda q:3,execute=lambda q:N(one=lambda:(3,4)))
    A=N(db=N(transaction=lambda:nullcontext(S)))
    assert session_expiry_distribution_report({1:3})['total']==3

def test_feature_7():
    from types import SimpleNamespace as N
    from contextlib import nullcontext
    S=N(scalar=lambda q:3,execute=lambda q:N(one=lambda:(3,4)))
    A=N(db=N(transaction=lambda:nullcontext(S)))
    assert session_capacity_report({'active':2},3)['available']==1

def test_feature_8():
    from types import SimpleNamespace as N
    from contextlib import nullcontext
    S=N(scalar=lambda q:3,execute=lambda q:N(one=lambda:(3,4)))
    A=N(db=N(transaction=lambda:nullcontext(S)))
    assert session_capacity_require({'active':2},3)['admitted']

def test_feature_9():
    from types import SimpleNamespace as N
    from contextlib import nullcontext
    S=N(scalar=lambda q:3,execute=lambda q:N(one=lambda:(3,4)))
    A=N(db=N(transaction=lambda:nullcontext(S)))
    assert session_capacity_fleet({'a':{'active':3}},3)['a']['admitted'] is False

def test_feature_10():
    from types import SimpleNamespace as N
    from contextlib import nullcontext
    S=N(scalar=lambda q:3,execute=lambda q:N(one=lambda:(3,4)))
    A=N(db=N(transaction=lambda:nullcontext(S)))
    assert session_capacity_response({'active':2},3).headers['cache-control']=='no-store'
