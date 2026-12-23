import pytest,hashlib,base64
from pyweb import oidc_verified_claims as m
def policy():return m.ClaimsPolicy('https://id.example','client',clock=lambda:1000,leeway=0)
def claims():return {'iss':'https://id.example','aud':['client'],'nonce':'n','iat':990,'exp':1100,'sub':'user','auth_time':980,'amr':['pwd','otp'],'acr':'high'}

def test_claims_audiences():
    assert m.claims_audiences(claims())==('client',)

def test_claims_token_age():
    assert m.claims_token_age(policy(),claims(),nonce='n',maximum_age=60)==10

def test_claims_authentication_age():
    with pytest.raises(ValueError):m.claims_authentication_age(policy(),claims(),nonce='n',maximum_age=10)

def test_claims_methods():
    assert m.claims_methods(claims())==frozenset({'pwd','otp'})

def test_claims_require_methods():
    with pytest.raises(ValueError):m.claims_require_methods(claims(),['hwk'])

def test_claims_require_acr():
    assert m.claims_require_acr(claims(),['high'])=='high'

def test_oidc_half_hash():
    assert m.oidc_half_hash('code','RS256')==base64.urlsafe_b64encode(hashlib.sha256(b'code').digest()[:16]).rstrip(b'=').decode()

def test_claims_require_hash():
    c=claims();c['at_hash']=m.oidc_half_hash('access','RS256');assert m.claims_require_hash(c,'at_hash','access',algorithm='RS256')

def test_verified_subject_key():
    assert m.verified_subject_key(policy(),claims(),nonce='n')==('https://id.example','user')

def test_validate_claim_assurance():
    assert m.validate_claim_assurance(policy(),claims(),nonce='n',methods=['otp'],acr=['high'])==('https://id.example','user')
