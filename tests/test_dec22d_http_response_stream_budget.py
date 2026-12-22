from pyweb.http_response_stream_budget import *

def test_feature_1():
    import asyncio,hashlib
    from io import BytesIO
    run=asyncio.run
    P=spool_policy(10)
    H=hashlib.sha256(b'a').hexdigest()
    async def source():yield b'a'
    assert P['max_bytes']==10

def test_feature_2():
    import asyncio,hashlib
    from io import BytesIO
    run=asyncio.run
    P=spool_policy(10)
    H=hashlib.sha256(b'a').hexdigest()
    async def source():yield b'a'
    assert spool_stream([b'a'],P).read()==b'a'

def test_feature_3():
    import asyncio,hashlib
    from io import BytesIO
    run=asyncio.run
    P=spool_policy(10)
    H=hashlib.sha256(b'a').hexdigest()
    async def source():yield b'a'
    assert spool_size(BytesIO(b'a'))==1

def test_feature_4():
    import asyncio,hashlib
    from io import BytesIO
    run=asyncio.run
    P=spool_policy(10)
    H=hashlib.sha256(b'a').hexdigest()
    async def source():yield b'a'
    assert list(spool_iter(BytesIO(b'ab'),chunk_size=1))==[b'a',b'b']

def test_feature_5():
    import asyncio,hashlib
    from io import BytesIO
    run=asyncio.run
    P=spool_policy(10)
    H=hashlib.sha256(b'a').hexdigest()
    async def source():yield b'a'
    assert spool_headers(BytesIO(b'a'))['Content-Length']=='1'

def test_feature_6():
    import asyncio,hashlib
    from io import BytesIO
    run=asyncio.run
    P=spool_policy(10)
    H=hashlib.sha256(b'a').hexdigest()
    async def source():yield b'a'
    assert spool_response([b'a'],P).headers['content-length']=='1'

def test_feature_7():
    import asyncio,hashlib
    from io import BytesIO
    run=asyncio.run
    P=spool_policy(10)
    H=hashlib.sha256(b'a').hexdigest()
    async def source():yield b'a'
    assert run(async_spool_stream(source(),P)).read()==b'a'

def test_feature_8():
    import asyncio,hashlib
    from io import BytesIO
    run=asyncio.run
    P=spool_policy(10)
    H=hashlib.sha256(b'a').hexdigest()
    async def source():yield b'a'
    assert run(async_spool_response(source(),P)).headers['content-length']=='1'

def test_feature_9():
    import asyncio,hashlib
    from io import BytesIO
    run=asyncio.run
    P=spool_policy(10)
    H=hashlib.sha256(b'a').hexdigest()
    async def source():yield b'a'
    assert spool_manifest(BytesIO(b'a'))['bytes']==1

def test_feature_10():
    import asyncio,hashlib
    from io import BytesIO
    run=asyncio.run
    P=spool_policy(10)
    H=hashlib.sha256(b'a').hexdigest()
    async def source():yield b'a'
    assert spool_verified_response([b'a'],P,H).headers['content-length']=='1'
