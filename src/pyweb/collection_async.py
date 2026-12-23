"""One-shot asynchronous collections with bounded ordered concurrency."""
import asyncio
import inspect
import math

from .collections import Collection


async def _call(callback, *args):
    value = callback(*args)
    return await value if inspect.isawaitable(value) else value


def _limit(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError("Invalid collection budget")
    return value


async def _source(items):
    if hasattr(items, "__aiter__"):
        iterator = aiter(items)
        try:
            async for item in iterator:
                yield item
        finally:
            close = getattr(iterator, "aclose", None)
            if callable(close):
                await close()
    else:
        iterator = iter(items)
        try:
            for item in iterator:
                yield item
        finally:
            close = getattr(iterator, "close", None)
            if callable(close):
                close()


class AsyncCollection:
    """Consumes a synchronous or asynchronous iterable once."""

    def __init__(self, items):
        self._items = _source(items)
        self._used = False

    def __aiter__(self):
        if self._used:
            raise RuntimeError("Async collection already consumed")
        self._used = True
        return self._items

    def map(self, callback, *, concurrency=1, timeout=None):
        if not callable(callback):
            raise TypeError("Expected callback")
        _limit(concurrency, 128)
        if timeout is not None and (type(timeout) not in (int, float)
                or not math.isfinite(timeout) or not 0 < timeout <= 300):
            raise ValueError("Invalid item timeout")

        async def apply(item):
            async with asyncio.timeout(timeout):
                return await _call(callback, item)

        async def generate():
            iterator = aiter(self)
            tasks = []
            try:
                while True:
                    for _ in range(concurrency):
                        try:
                            item = await anext(iterator)
                        except StopAsyncIteration:
                            break
                        tasks.append(asyncio.create_task(apply(item)))
                    if not tasks:
                        return
                    # Gather before yielding: failures cannot strand background tasks.
                    values = await asyncio.gather(*tasks)
                    tasks.clear()
                    for value in values:
                        yield value
            finally:
                for task in tasks:
                    task.cancel()
                if tasks:
                    await asyncio.gather(*tasks, return_exceptions=True)
                await iterator.aclose()
        return AsyncCollection(generate())

    def filter(self, predicate, **options):
        if not callable(predicate):
            raise TypeError("Expected predicate")

        async def check(item):
            result = await _call(predicate, item)
            if type(result) is not bool:
                raise TypeError("Expected boolean predicate result")
            return result, item

        async def generate():
            iterator = aiter(self.map(check, **options))
            try:
                async for matched, item in iterator:
                    if matched:
                        yield item
            finally:
                await iterator.aclose()
        return AsyncCollection(generate())

    def reject(self, predicate, **options):
        if not callable(predicate):
            raise TypeError("Expected predicate")

        async def inverse(item):
            result = await _call(predicate, item)
            if type(result) is not bool:
                raise TypeError("Expected boolean predicate result")
            return not result
        return self.filter(inverse, **options)

    def take(self, count):
        if type(count) is not int or not 0 <= count <= 1000000:
            raise ValueError("Invalid take count")

        async def generate():
            if not count:
                return
            iterator = aiter(self)
            try:
                for _ in range(count):
                    try:
                        yield await anext(iterator)
                    except StopAsyncIteration:
                        return
            finally:
                await iterator.aclose()
        return AsyncCollection(generate())

    def chunk(self, size):
        _limit(size, 10000)

        async def generate():
            iterator = aiter(self)
            try:
                batch = []
                async for item in iterator:
                    batch.append(item)
                    if len(batch) == size:
                        yield tuple(batch)
                        batch.clear()
                if batch:
                    yield tuple(batch)
            finally:
                await iterator.aclose()
        return AsyncCollection(generate())

    async def collect(self, *, maximum=10000):
        _limit(maximum, 1000000)
        iterator = aiter(self)
        rows = []
        try:
            async for item in iterator:
                if len(rows) >= maximum:
                    raise ValueError("Collection exceeds budget")
                rows.append(item)
            return Collection(rows)
        finally:
            await iterator.aclose()

    async def reduce(self, callback, initial, *, maximum=10000):
        if not callable(callback):
            raise TypeError("Expected callback")
        _limit(maximum, 1000000)
        iterator = aiter(self)
        count = 0
        try:
            async for item in iterator:
                count += 1
                if count > maximum:
                    raise ValueError("Collection exceeds budget")
                initial = await _call(callback, initial, item)
            return initial
        finally:
            await iterator.aclose()


def collect_async(items):
    return AsyncCollection(items)
