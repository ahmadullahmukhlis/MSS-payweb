from pyweb.validation import Validator

def test_cidr_validates_network_boundaries():
    v=Validator({"network":"required|cidr"})
    for value in ("192.0.2.0/24","2001:db8::/32","0.0.0.0/0"):
        assert v.passes({"network":value})
    for value in ("192.0.2.1/24","192.0.2.1","192.0.2.0/33","2001:db8::/129","192.0.2.0/255.255.255.0",True):
        assert v.fails({"network":value})
