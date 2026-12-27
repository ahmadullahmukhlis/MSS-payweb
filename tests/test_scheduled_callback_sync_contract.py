import pytest
from pyweb.watcher_hooks import Buffer, CURRENT, run_scheduled

@pytest.mark.parametrize("capture", [False, True])
def test_scheduled_callback_rejects_coroutine_result(capture):
    async def callback():
        return 1
    buffer = Buffer(None, "test", 10, 100)
    token = CURRENT.set(buffer if capture else None)
    try:
        with pytest.raises(TypeError, match="synchronous"):
            run_scheduled(object(), callback)
    finally:
        CURRENT.reset(token)
    if capture:
        assert buffer.events[0]["outcome"] == "error"

def test_scheduled_callback_preserves_sync_result():
    assert run_scheduled(object(), lambda: 42) == 42

def test_scheduled_callback_closes_hidden_coroutine():
    async def work():
        return 1
    coroutine = work()
    with pytest.raises(TypeError):
        run_scheduled(object(), lambda: coroutine)
    assert coroutine.cr_frame is None
