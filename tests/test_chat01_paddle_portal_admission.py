import pytest
from pyweb.paddle_portal import Portal, portal_url
from pyweb.cashier_paddle import PaddleBilling

def test_del_url():
    with pytest.raises(ValueError):
        portal_url("https://customer-portal.paddle.com/\x7f")

def test_policy_before_transport(monkeypatch):
    monkeypatch.setattr(PaddleBilling,"__init__",lambda *a,**k:pytest.fail("transport allocated"))
    with pytest.raises(TypeError):
        Portal(authorize=None)

def portal():
    p=object.__new__(Portal)
    p.authorize=lambda *a:True
    p.subscription=lambda *a:pytest.fail("unexpected network call")
    return p

@pytest.mark.parametrize("ids", [["sub_"+"a"*26,[]], ["sub_"+"a"*26]*2])
def test_invalid_selection(ids):
    with pytest.raises(ValueError):
        portal().create("user","ctm_"+"a"*26,ids)

@pytest.mark.parametrize("urls", [None,[],{"general":None}])
def test_response_shape(urls):
    p=portal()
    customer="ctm_"+"a"*26
    p._call=lambda *a,**k:{"customer_id":customer,"urls":urls}
    with pytest.raises(ValueError):
        p.create("user",customer)
