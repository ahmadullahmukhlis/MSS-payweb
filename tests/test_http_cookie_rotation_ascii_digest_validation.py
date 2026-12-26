import pytest
from pyweb.http_cookie_prefix_policy import auth_cookie_rotation_policy,auth_cookie_rotation_digest,auth_cookie_require_policy

def test_digest_format():
    policy=auth_cookie_rotation_policy("__Host-current",["__Host-previous"])
    digest=auth_cookie_rotation_digest(policy)
    assert auth_cookie_require_policy(policy,digest)==policy
    for invalid in ("é"*64,"0"*63,"0"*65,digest.upper(),"0"*64,None):
        with pytest.raises(ValueError):auth_cookie_require_policy(policy,invalid)
