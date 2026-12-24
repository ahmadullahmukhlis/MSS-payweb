import httpx
import pytest
from pyweb.scout import MeiliEngine

@pytest.mark.parametrize("hits",[[{"title":"missing"}],[{"id":"a"},{"id":"a"}],
                                  [{"id":True}],[{"id":"../a"}]])
def test_provider_hit_identity_validation(hits):
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,json={"hits":hits}))) as client:
        engine=MeiliEngine("https://example.test","secret","demo",fields=["id","title"],client=client)
        with pytest.raises(ValueError):engine.search("query")

@pytest.mark.parametrize("payload",[{"nested":{1:"value"}},{"tuple":(1,2)},{"bad":float("nan")}])
def test_lossy_index_payload_rejected_before_network(payload):
    with httpx.Client(transport=httpx.MockTransport(lambda r:pytest.fail("unexpected network"))) as client:
        engine=MeiliEngine("https://example.test","secret","demo",fields=["id","title"],client=client)
        with pytest.raises((ValueError,TypeError)):
            engine.index_documents([{"id":"a","title":payload}])
