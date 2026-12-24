import asyncio
import pytest
from pyweb.testing_async_http_transport import AsyncHttpFake

def test_inventory_history_and_body():
    async def run():
        async with AsyncHttpFake() as fake:
            fake.respond("POST","/a",status=201).respond("POST","/a",status=202)
            assert fake.pending_count()==2
            fake.assert_pending("POST","/a",2)
            fake.assert_no_requests()
            fake.assert_not_requested("GET","/a")
            await fake.client.post("/a",content=b"payload")
            fake.assert_body("POST","/a",b"payload")
            fake.assert_header_absent("POST","/a","authorization")
            assert fake.request_count()==1
            with pytest.raises(AssertionError):fake.assert_no_requests()
            fake.reset_requests()
            fake.assert_no_requests()
            assert fake.pending_count()==1
            await fake.client.post("/a",content=b"second")
            fake.assert_consumed()
    asyncio.run(run())

def test_query_order_and_duplicate_keys():
    async def run():
        async with AsyncHttpFake() as fake:
            fake.respond("GET","/search?q=a&q=b&n=1",json={})
            await fake.client.get("/search",params=[("q","a"),("q","b"),("n","1")])
            fake.assert_query("GET","/search",[("q","a"),("q","b"),("n","1")])
            with pytest.raises(AssertionError):
                fake.assert_query("GET","/search",[("q","b"),("q","a"),("n","1")])
    asyncio.run(run())

def test_full_json_sequence_not_only_latest():
    async def run():
        async with AsyncHttpFake() as fake:
            for _ in range(2):fake.respond("POST","/a",json={})
            await fake.client.post("/a",json={"n":1})
            await fake.client.post("/a",json={"n":2})
            fake.assert_all_json("POST","/a",[{"n":1},{"n":2}])
            with pytest.raises(AssertionError):fake.assert_all_json("POST","/a",[{"n":2}])
            with pytest.raises(AssertionError):fake.assert_all_json("POST","/a",[{"n":2},{"n":2}])
    asyncio.run(run())
