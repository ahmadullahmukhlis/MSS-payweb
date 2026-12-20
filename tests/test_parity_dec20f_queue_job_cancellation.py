import pytest
from contextlib import contextmanager
from types import SimpleNamespace
from pyweb.queue_job_cancellation import cancellation_preview

def test_async_authorization():
    class DB:
        @contextmanager
        def transaction(self):
            yield SimpleNamespace(get=lambda *a:object())
    async def policy(*args):return True
    with pytest.raises(TypeError):cancellation_preview(SimpleNamespace(db=DB()),1,authorize=policy,actor="admin")
