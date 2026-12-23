import asyncio
from pyweb import notification_async_fanout as m
def test_delivery():
    async def good(r,v):return True
    async def slow(r,v):await asyncio.sleep(1)
    async def run():
        outcomes=await m.async_fanout({"good":good,"slow":slow},1,{},seconds=.001)
        assert m.accepted(outcomes)==("good",)
        assert m.delivery_report(outcomes)["errors"]["slow"]=="TimeoutError"
        recovered=await m.async_retry({"good":good,"slow":good},1,{},outcomes,retry_errors=["TimeoutError"])
        assert m.failed(recovered)==()
    asyncio.run(run())
