import pytest
from pyweb.ai_provider_credential_origin_policy import *

def test_provider_https_origin():
    assert provider_https_origin("https://EXAMPLE.com:443/v1")=="https://example.com"

def test_provider_origin_inventory():
    assert provider_origin_inventory(["https://a.example"])==("https://a.example",)

def test_provider_require_origin():
    assert provider_require_origin("https://a.example/v1",["https://a.example"])=="https://a.example"

def test_provider_model_name():
    assert provider_model_name("model-v1")=="model-v1"

def test_provider_credential():
    assert provider_credential("test-key")=="test-key"

def test_provider_endpoint_report():
    assert provider_endpoint_report("https://a.example/v1","m",allowed_origins=["https://a.example"])["model"]=="m"

def test_provider_origin_intersection():
    assert provider_origin_intersection(["https://a.example"],["https://a.example"])==("https://a.example",)

def test_provider_origin_diff():
    assert provider_origin_diff(["https://a.example"],["https://b.example"])["added"]==("https://b.example",)

def test_provider_checked_config():
    assert config_test()

def test_provider_require_same_origin():
    assert provider_require_same_origin("https://a.example/v1","https://a.example/v2")=="https://a.example"

def config_test():
    from unittest.mock import patch
    with patch("pyweb.ai_provider_credential_origin_policy.OpenAICompatible") as cls:
        provider_checked_config("https://a.example/v1","key","m",allowed_origins=["https://a.example"])
        return cls.call_count==1
def test_userinfo_denied():
    with pytest.raises(ValueError): provider_https_origin("https://a.example@b.example")
def test_unknown_origin():
    with pytest.raises(ValueError): provider_require_origin("https://b.example/v1",["https://a.example"])
def test_credentials_not_reported():
    assert set(provider_endpoint_report("https://a.example/v1","m",allowed_origins=["https://a.example"]))=={"origin","model","embedding_model"}
