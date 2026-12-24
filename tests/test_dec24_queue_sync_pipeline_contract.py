import pytest
from pyweb.queue_handler_middleware_pipeline import (
    JobPipeline,conditional_middleware,authorize_middleware,
    transform_middleware,result_middleware,single_continuation,
)

async def async_callback(value):
    return value

def test_sync_handler_rejects_awaitable():
    with pytest.raises(TypeError):
        JobPipeline(async_callback)(1)

def test_sync_middleware_rejects_awaitable():
    async def middleware(value,proceed):
        return proceed(value)
    with pytest.raises(TypeError):
        JobPipeline(lambda v:v,[middleware])(1)

@pytest.mark.parametrize("factory",[conditional_middleware,authorize_middleware,transform_middleware,result_middleware])
def test_async_callbacks_not_silently_accepted(factory):
    middleware=factory(async_callback,lambda v,p:p(v)) if factory is conditional_middleware else factory(async_callback)
    with pytest.raises(TypeError):
        JobPipeline(lambda v:v,[middleware])(1)

@pytest.mark.parametrize("strict",[True,False])
def test_expired_continuation(strict):
    retained=[]
    def middleware(value,proceed):
        retained.append(proceed)
        return value
    pipeline=JobPipeline(lambda v:pytest.fail("expired invocation"),[middleware],single_use=strict)
    assert pipeline(1)==1
    with pytest.raises(RuntimeError):
        retained[0](2)

def test_non_strict_allows_multiple_active_calls():
    def middleware(value,proceed):
        return proceed(value)+proceed(value+1)
    assert JobPipeline(lambda v:v*2,[middleware])(1)==6

def test_guarded_continuation_expires():
    retained=[]
    def middleware(value,proceed):
        retained.append(proceed)
        return value
    assert single_continuation(middleware)(1,lambda v:v)==1
    with pytest.raises(RuntimeError):
        retained[0](2)
