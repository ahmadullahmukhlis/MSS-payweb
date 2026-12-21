from pyweb.async_pipeline import AsyncPipeline

def test_transform():
    import asyncio
    p=AsyncPipeline()
    assert asyncio.run(p.transform(lambda x:x+1).then_return(2))==3

def test_transform_result():
    import asyncio
    p=AsyncPipeline()
    assert asyncio.run(p.transform_result(lambda x:x*2).then_return(2))==4

def test_authorize():
    import asyncio
    p=AsyncPipeline()
    assert asyncio.run(p.authorize(lambda x:x>0).then_return(2))==2

def test_conditional():
    import asyncio
    p=AsyncPipeline()
    assert asyncio.run(p.conditional(lambda x:False,lambda x,n:0).then_return(2))==2

def test_tap():
    import asyncio
    p=AsyncPipeline()
    assert asyncio.run(p.tap(lambda x:None).then_return(2))==2

def test_recover():
    import asyncio
    p=AsyncPipeline()
    assert asyncio.run(p.recover((ZeroDivisionError,),lambda exc:3).run(2,lambda x:1/0))==3

def test_timeout():
    import asyncio
    p=AsyncPipeline()
    assert asyncio.run(p.timeout(1).then_return(2))==2

def test_run_many():
    import asyncio
    p=AsyncPipeline()
    assert asyncio.run(p.run_many([1,2],lambda x:x+1))==(2,3)

def test_run_settled():
    import asyncio
    p=AsyncPipeline()
    assert asyncio.run(p.run_settled([1,2],lambda x:x))['results']==((0,1),(1,2))

def test_compose():
    import asyncio
    p=AsyncPipeline()
    assert asyncio.run(p.transform(lambda x:x+1).compose(p.transform(lambda x:x*2)).then_return(2))==6
