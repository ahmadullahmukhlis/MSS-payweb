import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from pyweb import database_async_session as db


@pytest.mark.parametrize("state_change",["remove","replace","none"])
def test_lifespan_disposes_engine_even_when_state_changes(monkeypatch,state_change):
    async def run():
        engine=SimpleNamespace(dispose=AsyncMock())
        factory=object()
        monkeypatch.setattr(db,"async_database_factory",lambda current:factory)
        app=SimpleNamespace(state=SimpleNamespace())
        replacement=object()
        async with db.async_database_lifespan(engine,attribute="sessions")(app):
            assert app.state.sessions is factory
            if state_change=="remove":del app.state.sessions
            if state_change=="replace":app.state.sessions=replacement
        engine.dispose.assert_awaited_once()
        if state_change=="replace":
            assert app.state.sessions is replacement
        else:
            assert not hasattr(app.state,"sessions")
    asyncio.run(run())
