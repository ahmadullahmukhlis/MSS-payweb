import asyncio
import httpx
import pytest
from fastapi import HTTPException
from pyweb.scout_search_errors import async_search_result,search_result

def test_async_search():
    async def success():return {"hits":[]}
    async def timeout():raise httpx.ReadTimeout("private")
    assert asyncio.run(async_search_result(success,headers={}))=={"hits":[]}
    with pytest.raises(HTTPException) as err:asyncio.run(async_search_result(timeout,headers={}))
    assert err.value.status_code==504
    with pytest.raises(HTTPException) as err:search_result(success,headers={})
    assert err.value.status_code==502
