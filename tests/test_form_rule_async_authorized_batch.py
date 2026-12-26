import asyncio
import pytest
from pyweb.form_json_rules import RuleJsonForm

def test_async_batch_preflight(monkeypatch):
    form=object.__new__(RuleJsonForm)
    calls=[]
    def result(row):
        calls.append(row)
        return {"valid":True,"data":row,"errors":{}}
    monkeypatch.setattr(form,"result",result)
    rows=[{"id":1},{"id":2}]
    async def deny(actor,index,row):return index==0
    with pytest.raises(PermissionError):
        asyncio.run(form.batch_result_async(rows,actor="owner",authorize=deny))
    assert not calls
    async def allow(actor,index,row):
        row["id"]=99
        return True
    report=asyncio.run(form.batch_result_async(rows,actor="owner",authorize=allow))
    assert report["accepted"]==2 and report["valid"]
    assert calls==rows==[{"id":1},{"id":2}]
