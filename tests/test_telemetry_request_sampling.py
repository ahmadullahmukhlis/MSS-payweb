import asyncio
from pyweb.telemetry_request_sampling import DiagnosticSampling,sampled

def test_sampling():
    values=[]
    async def app(scope,receive,send):
        values.append(sampled.get())
    middleware=DiagnosticSampling(app,rate=0,always_paths=["/health"])
    asyncio.run(middleware({"type":"http","path":"/health"},None,None))
    asyncio.run(middleware({"type":"http","path":"/private"},None,None))
    assert values==[True,False]
    assert not sampled.get()
