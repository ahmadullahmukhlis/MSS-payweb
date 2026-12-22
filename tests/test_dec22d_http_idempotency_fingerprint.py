from pyweb.http_idempotency_fingerprint import *

def test_feature_1():
    S=idempotency_snapshot(201,b'x',{'content-type':'text/plain'})
    E=envelope_v2('POST','/x',{},principal='u',key='k')
    assert S['status']==201

def test_feature_2():
    S=idempotency_snapshot(201,b'x',{'content-type':'text/plain'})
    E=envelope_v2('POST','/x',{},principal='u',key='k')
    assert idempotency_snapshot_document(S)['body']=='eA=='

def test_feature_3():
    S=idempotency_snapshot(201,b'x',{'content-type':'text/plain'})
    E=envelope_v2('POST','/x',{},principal='u',key='k')
    assert idempotency_snapshot_load(idempotency_snapshot_document(S))==S

def test_feature_4():
    S=idempotency_snapshot(201,b'x',{'content-type':'text/plain'})
    E=envelope_v2('POST','/x',{},principal='u',key='k')
    assert len(idempotency_snapshot_digest(S))==64

def test_feature_5():
    S=idempotency_snapshot(201,b'x',{'content-type':'text/plain'})
    E=envelope_v2('POST','/x',{},principal='u',key='k')
    assert idempotency_snapshot_response(S,replayed=True).headers['idempotency-replayed']=='true'

def test_feature_6():
    S=idempotency_snapshot(201,b'x',{'content-type':'text/plain'})
    E=envelope_v2('POST','/x',{},principal='u',key='k')
    assert idempotency_record(E,S)['envelope']==E

def test_feature_7():
    S=idempotency_snapshot(201,b'x',{'content-type':'text/plain'})
    E=envelope_v2('POST','/x',{},principal='u',key='k')
    assert idempotency_record_replay(idempotency_record(E,S),E).body==b'x'

def test_feature_8():
    S=idempotency_snapshot(201,b'x',{'content-type':'text/plain'})
    E=envelope_v2('POST','/x',{},principal='u',key='k')
    assert idempotency_claim_result('claimed')=='claimed'

def test_feature_9():
    S=idempotency_snapshot(201,b'x',{'content-type':'text/plain'})
    E=envelope_v2('POST','/x',{},principal='u',key='k')
    assert idempotency_execute(E,lambda e:'claimed',lambda e,r:True,lambda:S).body==b'x'

def test_feature_10():
    S=idempotency_snapshot(201,b'x',{'content-type':'text/plain'})
    E=envelope_v2('POST','/x',{},principal='u',key='k')
    assert idempotency_execution_service(lambda e:'claimed',lambda e,r:True)(E,lambda:S).status_code==201
