from pyweb.orm_transaction_retry import *

def test_feature_1():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class SerializationError(Exception):sqlstate='40001'
    ERR=DBAPIError('SELECT 1',{},SerializationError(),False)
    P=retry_policy()
    D=N(transaction=lambda:nullcontext(None))
    assert retry_sqlstate(ERR)=='40001'

def test_feature_2():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class SerializationError(Exception):sqlstate='40001'
    ERR=DBAPIError('SELECT 1',{},SerializationError(),False)
    P=retry_policy()
    D=N(transaction=lambda:nullcontext(None))
    assert retry_is_transient(ERR)

def test_feature_3():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class SerializationError(Exception):sqlstate='40001'
    ERR=DBAPIError('SELECT 1',{},SerializationError(),False)
    P=retry_policy()
    D=N(transaction=lambda:nullcontext(None))
    assert P['attempts']==3

def test_feature_4():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class SerializationError(Exception):sqlstate='40001'
    ERR=DBAPIError('SELECT 1',{},SerializationError(),False)
    P=retry_policy()
    D=N(transaction=lambda:nullcontext(None))
    assert retry_delays(P)==(.05,.1)

def test_feature_5():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class SerializationError(Exception):sqlstate='40001'
    ERR=DBAPIError('SELECT 1',{},SerializationError(),False)
    P=retry_policy()
    D=N(transaction=lambda:nullcontext(None))
    assert retry_report(ERR,1,P)['retry']

def test_feature_6():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class SerializationError(Exception):sqlstate='40001'
    ERR=DBAPIError('SELECT 1',{},SerializationError(),False)
    P=retry_policy()
    D=N(transaction=lambda:nullcontext(None))
    assert transact_observed(D,lambda s:1,P)==1

def test_feature_7():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class SerializationError(Exception):sqlstate='40001'
    ERR=DBAPIError('SELECT 1',{},SerializationError(),False)
    P=retry_policy()
    D=N(transaction=lambda:nullcontext(None))
    assert round(retry_budget_seconds(P),2)==.15

def test_feature_8():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class SerializationError(Exception):sqlstate='40001'
    ERR=DBAPIError('SELECT 1',{},SerializationError(),False)
    P=retry_policy()
    D=N(transaction=lambda:nullcontext(None))
    assert retry_require_budget(P,1)==P

def test_feature_9():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class SerializationError(Exception):sqlstate='40001'
    ERR=DBAPIError('SELECT 1',{},SerializationError(),False)
    P=retry_policy()
    D=N(transaction=lambda:nullcontext(None))
    assert retry_service(D,P)(lambda s:2)==2

def test_feature_10():
    from contextlib import nullcontext
    from types import SimpleNamespace as N
    class SerializationError(Exception):sqlstate='40001'
    ERR=DBAPIError('SELECT 1',{},SerializationError(),False)
    P=retry_policy()
    D=N(transaction=lambda:nullcontext(None))
    assert retry_outcome_counts([retry_report(ERR,1,P)])=={'retry':1}
