from contextlib import AsyncExitStack,asynccontextmanager

def managed_lifespan(*factories):
    if not all(callable(f) for f in factories):raise TypeError("Resource factory required")
    @asynccontextmanager
    async def lifespan(app):
        async with AsyncExitStack() as stack:
            for factory in factories:
                await stack.enter_async_context(factory(app))
            yield
    return lifespan
