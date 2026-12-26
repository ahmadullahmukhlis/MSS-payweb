import asyncio
import pytest
from pyweb import container_service_dependency as service

def test_pipeline_frozen(monkeypatch):
    async def resolve(request):return 1
    monkeypatch.setattr(service,"resolve_async_service",lambda key:resolve)
    transforms=[lambda value:value+1]
    dependency=service.resolve_async_pipeline("number",transforms)
    transforms.append(lambda value:99)
    assert asyncio.run(dependency(None))==2
    with pytest.raises(TypeError):service.resolve_async_authorized_contracts({"number":int},None)
