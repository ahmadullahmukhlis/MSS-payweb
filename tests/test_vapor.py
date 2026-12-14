import pytest
from pyweb.vapor import LambdaConfig,handler

def test_manifest_is_not_public_by_default():
    config=LambdaConfig("Demo",timeout=15)
    props=config.manifest()["Resources"]["Demo"]["Properties"]
    assert props["Handler"]=="lambda_entry.handler"
    assert props["Timeout"]==15 and "Events" not in props
    assert "APP_KEY" not in props["Environment"]["Variables"]

def test_adapter_passes_explicit_lifespan():
    async def app(scope,receive,send):pass
    assert handler(app,factory=lambda app,**kwargs:kwargs)=={"lifespan":"off"}
    with pytest.raises(ValueError):LambdaConfig("Demo",timeout=30)
    with pytest.raises(ValueError):handler(app,lifespan="invalid")
