from pyweb.testing_httpx_exact_query_contract import QueryRequest,QueryContractTransport
def _exercise(factory):
    with factory([QueryRequest('GET','/items')]) as client: return client.get('/items').status_code==200
from pyweb.testing_httpx_exact_query_contract import query_request, query_request_from_url, query_contract_remaining, query_contract_progress, query_contract_next, query_contract_reset, query_contract_assert_consumed, query_contract_client, query_contract_run, query_request_document

def test_query_request():
    t=QueryContractTransport([QueryRequest('GET','/items')])
    assert query_request('GET','/items',[('tag','a')]).query==( ('tag','a'),)


def test_query_request_from_url():
    t=QueryContractTransport([QueryRequest('GET','/items')])
    assert query_request_from_url('GET','/items?tag=a&tag=b').query==( ('tag','a'),('tag','b'))


def test_query_contract_remaining():
    t=QueryContractTransport([QueryRequest('GET','/items')])
    assert query_contract_remaining(t)==1


def test_query_contract_progress():
    t=QueryContractTransport([QueryRequest('GET','/items')])
    assert query_contract_progress(t)['total']==1


def test_query_contract_next():
    t=QueryContractTransport([QueryRequest('GET','/items')])
    assert query_contract_next(t).path=='/items'


def test_query_contract_reset():
    t=QueryContractTransport([QueryRequest('GET','/items')])
    assert query_contract_reset(t) is t


def test_query_contract_assert_consumed():
    t=QueryContractTransport([QueryRequest('GET','/items')])
    assert query_contract_assert_consumed(t,0)


def test_query_contract_client():
    t=QueryContractTransport([QueryRequest('GET','/items')])
    assert _exercise(query_contract_client)


def test_query_contract_run():
    t=QueryContractTransport([QueryRequest('GET','/items')])
    assert query_contract_run([QueryRequest('GET','/items')],lambda c:c.get('/items').status_code)==200


def test_query_request_document():
    t=QueryContractTransport([QueryRequest('GET','/items')])
    assert query_request_document(QueryRequest('GET','/items'))['method']=='GET'
