"""Single-pass collection controls. All timing uses monotonic seconds."""
from math import isfinite
from time import monotonic, sleep


def _duration(value):
    if type(value) not in (float, int) or not isfinite(value) or value < 0:
        raise ValueError("Expected finite nonnegative seconds")
    return value


class StreamControls:
    @staticmethod
    def _stream_result(items):
        from .collections import LazyCollection
        return LazyCollection(items)

    def remember(self, *, max_items=100000):
        """Replay a finite stream from the beginning, caching only on demand.

        The original stream transfers ownership to this view. Each iteration
        starts at zero. Concurrent threads are unsupported.
        """
        if type(max_items) is not int or max_items < 0:
            raise ValueError("Invalid cache limit")
        source = iter(self)
        cache = []
        overflow = False

        def replay():
            nonlocal overflow
            index = 0
            while True:
                if index == len(cache):
                    if overflow:
                        raise ValueError("Replay limit exceeded")
                    try:
                        item = next(source)
                    except StopIteration:
                        return
                    if index >= max_items:
                        overflow = True
                        raise ValueError("Replay limit exceeded")
                    cache.append(item)
                yield cache[index]
                index += 1

        from .collections import LazyCollection

        class Replay(LazyCollection):
            def __iter__(self):
                return replay()

        return Replay(())

    def take_until_timeout(self, seconds, *, clock=monotonic):
        """Stop pulling at the deadline measured from this call. Cannot cancel blocking reads."""
        deadline = clock() + _duration(seconds)

        def generate():
            source = iter(self)
            while clock() < deadline:
                try:
                    item = next(source)
                except StopIteration:
                    return
                if clock() >= deadline:
                    return
                yield item

        return self._stream_result(generate())

    def throttle(self, seconds, *, clock=monotonic, sleeper=sleep):
        """Space deliveries by at least the interval, including downstream work."""
        interval = _duration(seconds)

        def generate():
            due = None
            for item in self:
                if due is not None:
                    delay = due - clock()
                    if delay > 0:
                        sleeper(delay)
                due = clock() + interval
                yield item

        return self._stream_result(generate())

    def chunk_by_weight(self, limit, weight=len):
        """Pack consecutive items under an integer budget, rejecting oversize items."""
        if type(limit) is not int or limit <= 0:
            raise ValueError("Invalid budget")

        def generate():
            batch = []
            total = 0
            for item in self:
                size = weight(item)
                if type(size) is not int or not 0 < size <= limit:
                    raise ValueError("Item weight outside budget")
                if total + size > limit:
                    yield batch
                    batch, total = [], 0
                batch.append(item)
                total += size
                if total == limit:
                    yield batch
                    batch, total = [], 0
            if batch:
                yield batch

        return self._stream_result(generate())

    def rescue(self, exception_type, fallback):
        """On a matching source failure, continue once with fallback(error)."""
        if not isinstance(exception_type, type) or not issubclass(exception_type, Exception):
            raise TypeError("Expected an Exception subclass")
        if not callable(fallback):
            raise TypeError("Expected a fallback factory")

        def generate():
            source = iter(self)
            while True:
                try:
                    item = next(source)
                except StopIteration:
                    return
                except exception_type as error:
                    yield from fallback(error)
                    return
                yield item

        return self._stream_result(generate())
