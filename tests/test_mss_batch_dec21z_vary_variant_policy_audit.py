from pyweb import http_response_vary_policy as m
from starlette.responses import Response
from starlette.datastructures import Headers
import pytest
def res(): return m.set_vary(Response(),'Accept','Accept-Language')
a=Headers({'accept':'application/json','accept-language':'en'})
b=Headers({'accept':'application/json','accept-language':'ps'})

def test_vary_require_reusable():
    assert m.vary_require_reusable(res()).status_code==200

def test_vary_safe_variant_key():
    assert m.vary_safe_variant_key(res(),a)!=m.vary_safe_variant_key(res(),b)

def test_vary_policy_difference():
    assert m.vary_policy_difference(res(),m.set_vary(Response(),'Accept'))['removed']==('accept-language',)

def test_vary_require_exact():
    assert m.vary_require_exact(res(),['accept-language','accept']).status_code==200

def test_vary_variant_groups():
    assert m.vary_variant_groups(res(),[a,b,a])==((0,2),(1,))

def test_vary_variant_count():
    assert m.vary_variant_count(res(),[a,b,a])==2

def test_vary_variant_budget():
    assert m.vary_variant_budget(res(),[a,a],maximum=1)==((0,1),)

def test_vary_require_shared_safe():
    assert m.vary_require_shared_safe(res(),['accept']).status_code==200

def test_vary_sensitive_dimensions():
    assert m.vary_sensitive_dimensions(m.set_vary(Response(),'Cookie'))==('cookie',)

def test_vary_reuse_report():
    assert m.vary_reuse_report(res())['reusable']

def test_no_store_denied():
    response=res();response.headers['Cache-Control']='no-store'
    with pytest.raises(ValueError): m.vary_safe_variant_key(response,a)
