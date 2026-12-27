import pytest
from pyweb.auth_guards import CallbackGuard

def test_invalid_callback():
    with pytest.raises(TypeError):CallbackGuard(None)

def test_async_callback_rejected():
    async def callback(request):return None
    with pytest.raises(TypeError):CallbackGuard(callback).resolve(None)
