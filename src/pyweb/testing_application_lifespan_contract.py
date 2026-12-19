from contextlib import asynccontextmanager
from collections.abc import Mapping
from fastapi import FastAPI

@asynccontextmanager
async def test_lifespan(app,*,expected_state=None):
    if not isinstance(app,FastAPI):raise TypeError("FastAPI application required")
    if expected_state is not None and (not isinstance(expected_state,Mapping) or len(expected_state)>100 or any(not isinstance(k,str) for k in expected_state)):raise ValueError("Invalid expected state")
    expected=None if expected_state is None else dict(expected_state)
    async with app.router.lifespan_context(app) as state:
        if expected is not None:
            if not isinstance(state,Mapping) or any(k not in state or state[k]!=v for k,v in expected.items()):raise AssertionError("Unexpected lifespan state")
        yield state
test_lifespan.__test__=False
