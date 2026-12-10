import httpx,pytest
from types import SimpleNamespace
from pyweb.billing_provider_price_catalog import PriceCatalog
def test_catalog():
    def mock(request):
        assert request.url.path=="/v1/prices/price_123"
        return httpx.Response(200,json={"id":"price_123","active":True,"unit_amount":1200,"currency":"usd","recurring":{"interval":"month"}})
    with httpx.Client(transport=httpx.MockTransport(mock)) as client:
        catalog=PriceCatalog(SimpleNamespace(prices={"basic":"price_123"},client=client,secret="synthetic"))
        assert catalog.inspect("basic")=={"plan":"basic","currency":"usd","amount_minor":1200,"interval":"month"}
        with pytest.raises(KeyError):catalog.inspect("unknown")
