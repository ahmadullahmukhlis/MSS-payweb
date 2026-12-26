import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from pyweb.orm_lazy_load_guard import guard_async_lazy_loads

def test_async_event_target():
    session=AsyncSession()
    with guard_async_lazy_loads(session,prevent=False) as report:
        assert report.snapshot()["lazy_loads"]==0
    with pytest.raises(TypeError):guard_async_lazy_loads(Session())
    with pytest.raises(ValueError):
        with guard_async_lazy_loads(session,max_lazy=-1):pass
