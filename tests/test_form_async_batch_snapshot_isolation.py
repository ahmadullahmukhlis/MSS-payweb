import asyncio
from pyweb.form_request_async import AsyncFormRequest

def test_sequential_batch_snapshot(monkeypatch):
    request=object.__new__(AsyncFormRequest)
    rows=[{"id":1},{"id":2}]
    async def validate(row):
        rows[1]["id"]=99
        return {"valid":True,"data":row,"errors":{}}
    monkeypatch.setattr(request,"validation_result_async",validate)
    result=asyncio.run(request.batch_results_async(rows))
    assert result[1]["data"]=={"id":2}
