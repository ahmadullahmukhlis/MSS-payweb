import asyncio
import pytest
from pyweb import monitoring_asgi_response_byte_count as m

def test_content_length():
    assert m.content_length([(b'content-length',b'42')])==42

def test_transfer_initial():
    assert m.transfer_initial({})['bytes']==0

def test_transfer_start():
    assert m.transfer_start(m.transfer_initial({}),{'status':200,'headers':[(b'content-length',b'1')]})['declared']==1

def test_transfer_body():
    s=m.transfer_body(m.transfer_initial({}),{'body':b'abc'});assert s['bytes']==3 and s['completed']

def test_transfer_bodyless():
    assert m.transfer_bodyless({'method':'HEAD','status':200})

def test_transfer_mismatch():
    s=m.transfer_start(m.transfer_initial({}),{'status':200,'headers':[(b'content-length',b'3')]});m.transfer_body(s,{'body':b'a'});assert m.transfer_mismatch(s)

def test_transfer_report():
    assert m.transfer_report({},m.transfer_body(m.transfer_initial({}),{'body':b'12'}),maximum=1)['over_budget']

def test_route_transfer_budget():
    assert m.route_transfer_budget({}, {'unmatched':10})==10

def test_transfer_metrics():
    records=[]
    async def app(scope,receive,send):
        await send({'type':'http.response.start','status':200,'headers':[]})
        await send({'type':'http.response.body','body':b'abc'})
    async def send(msg): pass
    asyncio.run(m.transfer_metrics(app,record=records.append,default=2)({'type':'http'},None,send));assert records[0]['over_budget']

def test_summarize_transfers():
    r=m.transfer_report({},m.transfer_body(m.transfer_initial({}),{'body':b'abc'}),maximum=1);assert m.summarize_transfers([r])['bytes']==3
