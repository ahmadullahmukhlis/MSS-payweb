import httpx
import pytest
from pyweb.scout import MeiliEngine

@pytest.mark.parametrize("hits",[[{"title":"missing"}],[{"id":"a"},{"id":"a"}],
                                  [{"id":True}],[{"id":"../a"}]])
def test_provider_hit_identity_validation(hits):
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,json={"hits":hits}))) as client:
        engine=MeiliEngine("https://example.test","secret","demo",fields=["id","title"],client=client)
        with pytest.raises(ValueError):engine.search("query")

@pytest.mark.parametrize("payload",[{"nested":{1:"value"}},{"tuple":(1,2)},{"bad":float("nan")},{"nested":[{"tuple":(1,2)}]},{"bad":{1,2}}])
def test_lossy_index_payload_rejected_before_network(payload):
    with httpx.Client(transport=httpx.MockTransport(lambda r:pytest.fail("unexpected network"))) as client:
        engine=MeiliEngine("https://example.test","secret","demo",fields=["id","title"],client=client)
        with pytest.raises((ValueError,TypeError)):
            engine.index_documents([{"id":"a","title":payload}])


def test_valid_nested_document_and_atomic_invalid_batch():
    import json
    requests=[]
    def handler(request):
        requests.append(json.loads(request.content))
        return httpx.Response(202,json={"taskUid":1})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        engine=MeiliEngine("https://example.test","secret","demo",fields=["id","title"],client=client)
        valid={"id":"a","title":{"nested":[1,True,None,{"text":"hello"}]}}
        with pytest.raises(TypeError):
            engine.index_documents([valid,{"id":"b","title":[(1,2)]}])
        assert not requests
        assert engine.index_documents([valid])==1
        assert requests==[[valid]]
