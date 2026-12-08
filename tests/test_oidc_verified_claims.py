import pytest
from pyweb.oidc_verified_claims import ClaimsPolicy

def test_claims():
    p=ClaimsPolicy("https://id.example.org","app",clock=lambda:100,leeway=0)
    claims={"iss":p.issuer,"aud":"app","nonce":"n","sub":"u","iat":90,"exp":110}
    assert p.validate(claims,nonce="n")=="u"
    assert p.discovery_url()=="https://id.example.org/.well-known/openid-configuration"
    with pytest.raises(ValueError):p.validate(claims,nonce="other")
    with pytest.raises(ValueError):p.validate({**claims,"aud":["app","other"]},nonce="n")
    with pytest.raises(ValueError):p.validate({**claims,"exp":100},nonce="n")
