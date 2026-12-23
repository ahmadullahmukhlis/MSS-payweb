import pytest
from unittest.mock import Mock
from pyweb import billing_stripe_portal_session as m
from pyweb.billing_advanced import StripeBilling
def billing():
    b=Mock(spec=StripeBilling);b._key.return_value='idem';b._call.return_value={'id':'bps_a','customer':'cus_a','url':'https://billing.stripe.com/p/session'};return b

def test_portal_return_url():
    with pytest.raises(ValueError):m.portal_return_url('https://other.example/path',['app.example'])

def test_portal_configuration():
    assert m.portal_configuration('bpc_a')=='bpc_a'

def test_portal_parameters():
    assert m.portal_parameters('cus_a','https://app.example/',allowed_hosts=['app.example'])['customer']=='cus_a'

def test_portal_response():
    assert m.portal_response({'id':'bps_a','customer':'cus_a','url':'https://billing.stripe.com/p/x'},'cus_a')['id']=='bps_a'

def test_portal_create_owned():
    b=billing();assert m.portal_create_owned(b,1,'cus_a',return_url='https://app.example',allowed_hosts=['app.example'],request_id='r')['id']=='bps_a'

def test_portal_return_registry():
    assert m.portal_return_registry({'settings':'https://app.example/settings'},['app.example'])['settings'].endswith('/settings')

def test_portal_route_target():
    with pytest.raises(ValueError):m.portal_route_target({'settings':'https://app.example/'},'unknown',['app.example'])

def test_portal_create_route():
    assert m.portal_create_route(billing(),1,'cus_a',routes={'home':'https://app.example/'},route='home',allowed_hosts=['app.example'],request_id='r')['id']=='bps_a'

def test_portal_public_response():
    assert m.portal_public_response({'url':'https://billing.stripe.com/p/x'}) .headers['cache-control']=='no-store'

def test_owned_portal_router():
    assert len(m.owned_portal_router(billing(),lambda:1,lambda u:'cus_a',routes={'home':'https://app.example/'},allowed_hosts=['app.example']).routes)==1
