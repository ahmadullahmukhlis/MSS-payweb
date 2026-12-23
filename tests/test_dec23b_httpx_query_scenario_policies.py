from pyweb.testing_httpx_exact_query_contract import *
def row(): return QueryRequest("GET","/items",(("id","1"),),200)
def transport(): return QueryContractTransport([row()])

def test_query_request_with_status():
    assert query_request_with_status(row(),404).status==404

def test_query_request_with_pairs():
    assert query_request_with_pairs(row(),[("q","a")]).query==(("q","a"),)

def test_query_request_add_pairs():
    assert query_request_add_pairs(row(),[("id","2")]).query==(("id","1"),("id","2"))

def test_query_request_without_keys():
    assert query_request_without_keys(row(),["id"]).query==()

def test_query_request_from_document():
    assert query_request_from_document(query_request_document(row()))==row()

def test_query_contract_documents():
    assert query_contract_documents(transport())[0]["path"]=="/items"

def test_query_contract_from_documents():
    assert query_contract_remaining(query_contract_from_documents([query_request_document(row())]))==1

def test_query_contract_assert_next():
    assert query_contract_assert_next(transport(),row())==row()

def test_query_contract_pending_documents():
    assert query_contract_pending_documents(transport())[0]["query"]==[["id","1"]]

def test_query_contract_concat():
    assert query_contract_remaining(query_contract_concat(transport(),transport()))==2
