from pyweb.http_client_origin_policy import *

def test_feature_1():
    import asyncio
    from types import SimpleNamespace
    origin='https://example.test'
    policy=OriginPolicy([origin])
    rules=[(origin,'/api',('GET',))]
    client=SimpleNamespace(request=lambda m,u,**opts:m)
    async def request(m,u,**opts):return m
    async_client=SimpleNamespace(request=request)
    assert origin_path_rule(policy,origin,'/api',('GET',))[1]=='/api'

def test_feature_2():
    import asyncio
    from types import SimpleNamespace
    origin='https://example.test'
    policy=OriginPolicy([origin])
    rules=[(origin,'/api',('GET',))]
    client=SimpleNamespace(request=lambda m,u,**opts:m)
    async def request(m,u,**opts):return m
    async_client=SimpleNamespace(request=request)
    assert len(origin_path_rules(policy,rules))==1

def test_feature_3():
    import asyncio
    from types import SimpleNamespace
    origin='https://example.test'
    policy=OriginPolicy([origin])
    rules=[(origin,'/api',('GET',))]
    client=SimpleNamespace(request=lambda m,u,**opts:m)
    async def request(m,u,**opts):return m
    async_client=SimpleNamespace(request=request)
    assert origin_path_check(policy,rules,'GET',origin+'/api/items').endswith('/api/items')

def test_feature_4():
    import asyncio
    from types import SimpleNamespace
    origin='https://example.test'
    policy=OriginPolicy([origin])
    rules=[(origin,'/api',('GET',))]
    client=SimpleNamespace(request=lambda m,u,**opts:m)
    async def request(m,u,**opts):return m
    async_client=SimpleNamespace(request=request)
    assert not origin_path_permits(policy,rules,'POST',origin+'/api/items')

def test_feature_5():
    import asyncio
    from types import SimpleNamespace
    origin='https://example.test'
    policy=OriginPolicy([origin])
    rules=[(origin,'/api',('GET',))]
    client=SimpleNamespace(request=lambda m,u,**opts:m)
    async def request(m,u,**opts):return m
    async_client=SimpleNamespace(request=request)
    assert origin_path_prepare(policy,rules,'GET',origin+'/api')[2]['follow_redirects'] is False

def test_feature_6():
    import asyncio
    from types import SimpleNamespace
    origin='https://example.test'
    policy=OriginPolicy([origin])
    rules=[(origin,'/api',('GET',))]
    client=SimpleNamespace(request=lambda m,u,**opts:m)
    async def request(m,u,**opts):return m
    async_client=SimpleNamespace(request=request)
    assert origin_path_request(policy,rules,client,'GET',origin+'/api')=='GET'

def test_feature_7():
    import asyncio
    from types import SimpleNamespace
    origin='https://example.test'
    policy=OriginPolicy([origin])
    rules=[(origin,'/api',('GET',))]
    client=SimpleNamespace(request=lambda m,u,**opts:m)
    async def request(m,u,**opts):return m
    async_client=SimpleNamespace(request=request)
    assert asyncio.run(origin_path_async_request(policy,rules,async_client,'GET',origin+'/api'))=='GET'

def test_feature_8():
    import asyncio
    from types import SimpleNamespace
    origin='https://example.test'
    policy=OriginPolicy([origin])
    rules=[(origin,'/api',('GET',))]
    client=SimpleNamespace(request=lambda m,u,**opts:m)
    async def request(m,u,**opts):return m
    async_client=SimpleNamespace(request=request)
    assert len(origin_path_plan(policy,rules,[{'method':'GET','url':origin+'/api'}]))==1

def test_feature_9():
    import asyncio
    from types import SimpleNamespace
    origin='https://example.test'
    policy=OriginPolicy([origin])
    rules=[(origin,'/api',('GET',))]
    client=SimpleNamespace(request=lambda m,u,**opts:m)
    async def request(m,u,**opts):return m
    async_client=SimpleNamespace(request=request)
    assert origin_path_batch(policy,rules,client,[{'method':'GET','url':origin+'/api'}])==('GET',)

def test_feature_10():
    import asyncio
    from types import SimpleNamespace
    origin='https://example.test'
    policy=OriginPolicy([origin])
    rules=[(origin,'/api',('GET',))]
    client=SimpleNamespace(request=lambda m,u,**opts:m)
    async def request(m,u,**opts):return m
    async_client=SimpleNamespace(request=request)
    assert origin_path_report(policy,rules,'DELETE',origin+'/api')['allowed'] is False
