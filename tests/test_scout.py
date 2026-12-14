import json
import httpx
import pytest
from pyweb.scout import MeiliEngine

def test_scoped_index_and_allowlisted_projection():
    calls = []
    def handler(request):
        calls.append(request)
        assert request.headers['authorization'] == 'Bearer search-key'
        if request.url.path == '/indexes/tenant_a/search':
            return httpx.Response(200, json={'hits':[{'id':'a','title':'Book','secret':'hidden'}]})
        if request.url.path == '/tasks/5':
            return httpx.Response(200, json={'indexUid':'tenant_b','status':'succeeded'})
        return httpx.Response(202, json={'taskUid':5})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        engine = MeiliEngine('https://search.example', 'search-key', 'tenant_a', fields=['id','title'], client=client)
        assert engine.index_documents([{'id':'a','title':'Book'}]) == 5
        assert engine.search('book') == [{'id':'a','title':'Book'}]
        assert engine.delete('a') == 5
        assert json.loads(calls[1].content)['attributesToRetrieve'] == ['id','title']
        with pytest.raises(PermissionError):
            engine.task(5)
        with pytest.raises(ValueError):
            engine.index_documents([{'id':'a','secret':'value'}])
        with pytest.raises(ValueError):
            engine.delete('../other')
