import pytest
from pyweb.cashier_paddle import PaddleBilling

@pytest.mark.parametrize("prices", [["basic"], {"": "pri_"+"a"*26}, {1: "pri_"+"a"*26}])
def test_invalid_catalog(prices):
    with pytest.raises(ValueError):
        PaddleBilling("secret", prices)

def test_invalid_plan():
    adapter=object.__new__(PaddleBilling)
    adapter.prices={}
    with pytest.raises(ValueError):
        adapter.checkout("ctm_"+"a"*26, [])

def test_resume_validated_before_io():
    adapter=object.__new__(PaddleBilling)
    with pytest.raises(ValueError):
        adapter.change("ctm_"+"a"*26, "sub_"+"a"*26, "resume")

def test_response_envelope():
    class Response:
        def raise_for_status(self): pass
        def json(self): return []
    class HTTP:
        def request(self,*args,**kwargs): return Response()
    adapter=object.__new__(PaddleBilling)
    adapter.http=HTTP()
    with pytest.raises(ValueError):
        adapter._call("GET","/transactions")
