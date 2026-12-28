import json
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock
import httpx
import pytest
from pyweb.vector_adapters import QdrantVectorIndex,PgVectorIndex
from pyweb import Database


def test_qdrant_create_upsert_search_delete():
    seen=[]
    created=False
    index=None
    def handler(request):
        nonlocal created
        path=request.url.path
        seen.append((request.method,path))
        assert request.headers['api-key']=='test-only'
        if path.endswith('/demo') and request.method=='GET':
            if not created:return httpx.Response(404)
            result={'config':{'params':{'vectors':{'size':2,'distance':'Cosine'}}}}
        elif path.endswith('/demo') and request.method=='PUT':
            assert json.loads(request.content)=={'vectors':{'size':2,'distance':'Cosine'}}
            created=True;result=True
        elif path.endswith('/points') and request.method=='PUT':
            point=json.loads(request.content)['points'][0]
            assert point=={'id':index.point_id('record'),'vector':[1.0,0.0],'payload':{'key':'record','text':'hello'}}
            assert request.url.params['wait']=='true'
            result={'status':'completed'}
        elif path.endswith('/query'):
            body=json.loads(request.content)
            assert body['params']=={'exact':True} and body['limit']==2
            result={'points':[{'id':index.point_id('record'),'score':1.0,'payload':{'key':'record','text':'hello'}}]}
        elif path.endswith('/delete'):
            assert json.loads(request.content)=={'points':[index.point_id('record')]}
            result={'status':'completed'}
        else:raise AssertionError(path)
        return httpx.Response(200,json={'status':'ok','result':result})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        index=QdrantVectorIndex('https://vectors.example','demo',2,api_key='test-only',client=client)
        index.initialize()
        index.put('record',[4,0],'hello')
        assert index.search([1,0],2)==[{'id':'record','text':'hello','score':1.0}]
        assert index.remove('record')
        index.close()
        assert not client.is_closed
    assert len(seen)==6


def test_qdrant_invalid_inputs_no_network():
    def never(request):raise AssertionError('Unexpected request')
    with httpx.Client(transport=httpx.MockTransport(never)) as client:
        index=QdrantVectorIndex('http://127.0.0.1:6333','demo',2,client=client)
        for value in ([0,0],[1],[True,1],[float('nan'),1],['1',0]):
            with pytest.raises(ValueError):index.put('record',value,'text')
        with pytest.raises(ValueError):index.search([1,0],101)
        with pytest.raises(ValueError):index.remove('')
        with pytest.raises(ValueError):QdrantVectorIndex('http://remote.example','demo',2,client=client)
        with pytest.raises(ValueError):QdrantVectorIndex('https://vectors.example','../x',2,client=client)


def test_qdrant_existing_schema_mismatch_and_no_redirect():
    body={'status':'ok','result':{'config':{'params':{'vectors':{'size':3,'distance':'Dot'}}}}}
    with httpx.Client(transport=httpx.MockTransport(lambda _:httpx.Response(200,json=body))) as client:
        with pytest.raises(ValueError):QdrantVectorIndex('https://vectors.example','demo',2,client=client).initialize()
    requests=[]
    def redirect(request):
        requests.append(request)
        return httpx.Response(302,headers={'Location':'https://elsewhere.example/'})
    with httpx.Client(transport=httpx.MockTransport(redirect),follow_redirects=True) as client:
        with pytest.raises(httpx.HTTPStatusError):QdrantVectorIndex('https://vectors.example','demo',2,api_key='secret',client=client).initialize()
    assert len(requests)==1


def test_pgvector_sql_and_bound_parameters():
    session=Mock()
    session.execute.return_value.scalar_one.return_value='vector(2)'
    @contextmanager
    def transaction():yield session
    db=SimpleNamespace(engine=SimpleNamespace(dialect=SimpleNamespace(name='postgresql')),transaction=transaction)
    index=PgVectorIndex(db,'tenant_a',2)
    index.initialize()
    key="a'; DROP TABLE users;--"
    index.put(key,[2,0],'hello')
    statement,params=session.execute.call_args.args
    assert key not in str(statement) and params['key']==key
    assert json.loads(params['embedding'])==[1.0,0.0]
    session.execute.return_value=[SimpleNamespace(record_key=key,content='hello',score=.9)]
    assert index.search([1,0])==[{'id':key,'text':'hello','score':.9}]
    statement,params=session.execute.call_args.args
    assert '<=>' in str(statement) and params['limit']==5
    session.execute.return_value=SimpleNamespace(rowcount=1)
    assert index.remove(key)
    assert PgVectorIndex(db,'tenant_b',2).table!=index.table
    with pytest.raises(ValueError):PgVectorIndex(Database('sqlite://'),'demo',2)


def test_pgvector_rejects_tampered_sql_identifiers_and_dimensions():
    session=Mock()
    @contextmanager
    def transaction():yield session
    db=SimpleNamespace(engine=SimpleNamespace(dialect=SimpleNamespace(name='postgresql')),transaction=transaction)
    index=PgVectorIndex(db,'tenant_a',2)
    with pytest.raises(AttributeError):index.table='other'
    index._table='invalid identifier'
    for operation in (index.initialize,lambda:index.put('a',[1,0],'text'),lambda:index.search([1,0]),lambda:index.remove('a')):
        with pytest.raises(ValueError):operation()
    session.execute.assert_not_called()
    index=PgVectorIndex(db,'tenant_a',2)
    index.dimensions='invalid'
    with pytest.raises(ValueError):index.initialize()
    session.execute.assert_not_called()
