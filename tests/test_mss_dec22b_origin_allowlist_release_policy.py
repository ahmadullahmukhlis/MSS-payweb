from pyweb import http_origin_normalization as m
from starlette.responses import Response
p=['https://example.com','https://other.com']

def test_origin_policy():
    assert m.origin_policy(p)['origins']==tuple(p)

def test_origin_policy_digest():
    assert m.origin_policy_digest(m.origin_policy(p))==m.origin_policy_digest(m.origin_policy(p[::-1]))

def test_origin_policy_verify():
    assert m.origin_policy_verify(m.origin_policy(p),m.origin_policy_digest(m.origin_policy(p)))['origins']==tuple(p)

def test_origin_policy_require():
    assert m.origin_policy_require(p[0],m.origin_policy(p))==p[0]

def test_origin_policy_apply():
    assert m.origin_policy_apply(Response(),p[0],m.origin_policy(p)).headers['access-control-allow-origin']==p[0]

def test_origin_policy_changes():
    assert m.origin_policy_changes(m.origin_policy(p),m.origin_policy(p[:1]))['removed']==(p[1],)

def test_origin_policy_restrict():
    assert m.origin_policy_restrict(m.origin_policy(p),m.origin_policy(p[:1]))['origins']==(p[0],)

def test_origin_policy_dependency():
    assert callable(m.origin_policy_dependency(m.origin_policy(p)))

def test_origin_policy_report():
    assert m.origin_policy_report(m.origin_policy(p[:1]),p)['denied']==(p[1],)

def test_origin_policy_require_batch():
    assert m.origin_policy_require_batch(m.origin_policy(p),p)==tuple(p)
