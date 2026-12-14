from contextlib import asynccontextmanager
from fastapi import FastAPI
@asynccontextmanager
async def test_lifespan(app):
    if not isinstance(app,FastAPI):raise TypeError("FastAPI application required")
    async with app.router.lifespan_context(app) as state:
        yield state
test_lifespan.__test__=False
