from starlette.responses import Response
from starlette.datastructures import Headers
from pyweb.http_response_vary_policy import varies_on

from pyweb.http_response_vary_policy import variant_key, vary_inventory, vary_union, vary_is_reusable, vary_require, vary_report, vary_variant_index, vary_select, vary_private, vary_negotiated

def test_variant_key():
    r=Response(headers={'Vary':'Accept'});h=Headers({'accept':'application/json'})
    assert variant_key(r,h)==variant_key(r,h)


def test_vary_inventory():
    r=Response(headers={'Vary':'Accept'});h=Headers({'accept':'application/json'})
    assert vary_inventory(['Accept','accept'])==('accept',)


def test_vary_union():
    r=Response(headers={'Vary':'Accept'});h=Headers({'accept':'application/json'})
    assert vary_union('Accept','Accept-Language')==('accept','accept-language')


def test_vary_is_reusable():
    r=Response(headers={'Vary':'Accept'});h=Headers({'accept':'application/json'})
    assert vary_is_reusable(r)


def test_vary_require():
    r=Response(headers={'Vary':'Accept'});h=Headers({'accept':'application/json'})
    assert vary_require(r,'accept') is r


def test_vary_report():
    r=Response(headers={'Vary':'Accept'});h=Headers({'accept':'application/json'})
    assert vary_report(r,h)['reusable']


def test_vary_variant_index():
    r=Response(headers={'Vary':'Accept'});h=Headers({'accept':'application/json'})
    assert list(vary_variant_index(r,[h,h]).values())==[(0,1)]


def test_vary_select():
    r=Response(headers={'Vary':'Accept'});h=Headers({'accept':'application/json'})
    assert vary_select(r,[h,Headers({'accept':'text/html'})],h)==(0,)


def test_vary_private():
    r=Response(headers={'Vary':'Accept'});h=Headers({'accept':'application/json'})
    assert vary_private(r).headers['cache-control']=='private, no-store'


def test_vary_negotiated():
    r=Response(headers={'Vary':'Accept'});h=Headers({'accept':'application/json'})
    assert varies_on(vary_negotiated(r,language=True),'accept-language')
