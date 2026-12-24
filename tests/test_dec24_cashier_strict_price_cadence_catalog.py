import httpx
import pytest
from types import SimpleNamespace
from pyweb.billing_advanced import BillingError
from pyweb.billing_provider_price_catalog import PriceCatalog,detailed_catalog_snapshot

@pytest.fixture
def service():
    calls=[]
    record={"id":"price_demo","active":True,"unit_amount":100,"currency":"usd",
            "type":"recurring","billing_scheme":"per_unit",
            "recurring":{"interval":"month","interval_count":3,"usage_type":"licensed"}}
    def handler(req):
        calls.append(req.url.path)
        return httpx.Response(200,json=record)
    with httpx.Client(transport=httpx.MockTransport(handler)) as provider:
        yield PriceCatalog(SimpleNamespace(client=provider,secret="test",
            prices={"a":"price_demo","alias":"price_demo"})),record,calls

def test_aliases_share_read_and_preserve_cadence(service):
    catalog,record,calls=service
    result=detailed_catalog_snapshot(catalog,["alias","a"],actor=1,authorize=lambda *a:True)
    assert list(result)==["alias","a"]
    assert result["a"]["interval_count"]==3
    assert result["a"]["usage_type"]=="licensed"
    assert result["a"] is not result["alias"]
    assert len(calls)==1

def test_one_time_price(service):
    catalog,record,calls=service
    record.update(type="one_time",recurring=None)
    assert detailed_catalog_snapshot(catalog,["a"],actor=1,authorize=lambda *a:True)["a"]["interval"] is None

def test_denial_before_provider(service):
    catalog,record,calls=service
    with pytest.raises(PermissionError):
        detailed_catalog_snapshot(catalog,["a","alias"],actor=1,authorize=lambda a,p:p=="a")
    assert not calls

@pytest.mark.parametrize("change",[{"interval_count":True},{"interval_count":0},{"usage_type":"unknown"},{"interval":"quarter"}])
def test_invalid_cadence(service,change):
    catalog,record,calls=service
    record["recurring"].update(change)
    with pytest.raises(BillingError):detailed_catalog_snapshot(catalog,["a"],actor=1,authorize=lambda *a:True)
