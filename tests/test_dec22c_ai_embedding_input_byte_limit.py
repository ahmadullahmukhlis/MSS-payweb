import asyncio,pytest
from pyweb.ai_embedding_input_byte_limit import *
class P:
    async def embed(self,text):return [len(text)]
def run(c):return asyncio.run(c)
def test_limits():assert embedding_async_limits(1,2)==(1,2)
def test_call():assert run(embedding_async_call(P(),"a",dimension=1))==(1,)
def test_batch():assert run(embedding_async_batch(P(),["a","bb"],dimension=1))==((1,),(2,))
def test_dedup():assert run(embedding_async_deduplicated(P(),["a","a"],dimension=1))==((1,),(1,))
def test_authorize():
    with pytest.raises(PermissionError):run(embedding_async_authorize(["a"],None,lambda *_:True))
def test_authorized():assert run(embedding_async_authorized(P(),["a"],actor=1,authorize=lambda *_:True,dimension=1))==((1,),)
def test_timeout():assert run(embedding_async_timeout(P(),["a"],seconds=1,dimension=1))==((1,),)
def test_service():assert run(embedding_async_service(P(),dimension=1)(["a"]))==((1,),)
def test_report():assert run(embedding_async_report(P(),["a","a"],dimension=1))["plan"]["unique_items"]==1
def test_partition():assert run(embedding_async_partitioned(P(),["a","b"],dimension=1,batch_bytes=1))==((1,),(1,))
