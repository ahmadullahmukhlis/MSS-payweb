"""One-shot asynchronous collections with bounded ordered concurrency."""
import asyncio
import inspect
import math
from contextlib import aclosing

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
            timer = asyncio.timeout(timeout)
            async with timer:
                result = await _call(callback, item)
            if timer.expired():
                raise TimeoutError('Collection item deadline exceeded')
            return result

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


    def skip(self,count):
        if type(count) is not int or not 0<=count<=1000000:
            raise ValueError("Invalid skip count")
        async def generate():
            async with aclosing(aiter(self)) as rows:
                for _ in range(count):
                    try:await anext(rows)
                    except StopAsyncIteration:return
                async for item in rows:yield item
        return AsyncCollection(generate())

    def enumerate(self,start=0):
        if type(start) is not int:raise ValueError("Invalid start")
        async def generate():
            index=start
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    yield index,item
                    index+=1
        return AsyncCollection(generate())

    def tap_each(self,callback):
        if not callable(callback):raise TypeError("Expected callback")
        async def apply(item):
            await _call(callback,item)
            return item
        return self.map(apply)

    def scan(self,callback,initial):
        if not callable(callback):raise TypeError("Expected reducer")
        async def generate():
            value=initial
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    value=await _call(callback,value,item)
                    yield value
        return AsyncCollection(generate())

    def distinct(self,key=None,*,maximum_keys=10000):
        _limit(maximum_keys,1000000)
        if key is not None and not callable(key):raise TypeError("Expected key callback")
        async def generate():
            seen=set()
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    marker=item if key is None else await _call(key,item)
                    if marker in seen:continue
                    if len(seen)>=maximum_keys:raise ValueError("Distinct key budget exceeded")
                    seen.add(marker)
                    yield item
        return AsyncCollection(generate())

    def take_while(self,predicate):
        if not callable(predicate):raise TypeError("Expected predicate")
        async def generate():
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    if not await _predicate(predicate,item):return
                    yield item
        return AsyncCollection(generate())

    def skip_while(self,predicate):
        if not callable(predicate):raise TypeError("Expected predicate")
        async def generate():
            skipping=True
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    if skipping:
                        skipping=await _predicate(predicate,item)
                        if skipping:continue
                    yield item
        return AsyncCollection(generate())

    async def first(self,predicate=None,*,default=None,maximum=10000):
        _limit(maximum,1000000)
        if predicate is not None and not callable(predicate):raise TypeError("Expected predicate")
        async with aclosing(aiter(self)) as rows:
            count=0
            async for item in rows:
                count+=1
                if count>maximum:raise ValueError("Collection exceeds budget")
                if predicate is None or await _predicate(predicate,item):return item
        return default

    async def any(self,predicate,*,maximum=10000):
        if not callable(predicate):raise TypeError("Expected predicate")
        sentinel=object()
        return await self.first(predicate,default=sentinel,maximum=maximum) is not sentinel

    async def all(self,predicate,*,maximum=10000):
        if not callable(predicate):raise TypeError("Expected predicate")
        async def inverse(item):return not await _predicate(predicate,item)
        return not await self.any(inverse,maximum=maximum)


    async def count(self, *, maximum=10000):
        return await self.reduce(lambda total, item: total + 1, 0, maximum=maximum)

    def pluck(self, key):
        from .collections import _selector
        return self.map(_selector(key))

    async def _selected(self, key, maximum):
        from .collections import _selector
        _limit(maximum, 1000000)
        select = _selector(key)
        async with aclosing(aiter(self)) as rows:
            count = 0
            async for item in rows:
                count += 1
                if count > maximum:
                    raise ValueError("Collection exceeds budget")
                yield await _call(select, item), item

    async def count_by(self, key=None, *, maximum=10000):
        counts = {}
        async with aclosing(self._selected(key, maximum)) as rows:
            async for marker, _ in rows:
                counts[marker] = counts.get(marker, 0) + 1
        return counts

    async def group_by(self, key, *, maximum=10000):
        groups = {}
        async with aclosing(self._selected(key, maximum)) as rows:
            async for marker, item in rows:
                groups.setdefault(marker, []).append(item)
        return {marker: Collection(items) for marker, items in groups.items()}

    async def key_by(self, key, *, maximum=10000):
        result = {}
        async with aclosing(self._selected(key, maximum)) as rows:
            async for marker, item in rows:
                result[marker] = item
        return result

    async def partition(self, predicate, *, maximum=10000):
        if not callable(predicate):
            raise TypeError("Expected predicate")
        yes, no = [], []
        async with aclosing(self._selected(None, maximum)) as rows:
            async for _, item in rows:
                (yes if await _predicate(predicate, item) else no).append(item)
        return Collection(yes), Collection(no)

    async def last(self, predicate=None, *, default=None, maximum=10000):
        if predicate is not None and not callable(predicate):
            raise TypeError("Expected predicate")
        result = default
        async with aclosing(self._selected(None, maximum)) as rows:
            async for _, item in rows:
                if predicate is None or await _predicate(predicate, item):
                    result = item
        return result

    async def sole(self, predicate=None, *, maximum=10000):
        if predicate is not None and not callable(predicate):
            raise TypeError("Expected predicate")
        missing = object()
        result = missing
        async with aclosing(self._selected(None, maximum)) as rows:
            async for _, item in rows:
                if predicate is None or await _predicate(predicate, item):
                    if result is not missing:
                        raise ValueError("Expected exactly one matching item")
                    result = item
        if result is missing:
            raise LookupError("No matching item")
        return result

    async def sum(self, key=None, *, maximum=10000):
        total = 0
        async with aclosing(self._selected(key, maximum)) as rows:
            async for value, _ in rows:
                total += value
        return total

    async def average(self, key=None, *, maximum=10000):
        from statistics import mean
        values = []
        async with aclosing(self._selected(key, maximum)) as rows:
            async for value, _ in rows:
                values.append(value)
        return mean(values) if values else None



    async def min(self, key=None, *, default=None, maximum=10000):
        missing = object()
        result = missing
        async with aclosing(self._selected(key, maximum)) as rows:
            async for value, _ in rows:
                if result is missing or value < result:
                    result = value
        return default if result is missing else result

    async def max(self, key=None, *, default=None, maximum=10000):
        missing = object()
        result = missing
        async with aclosing(self._selected(key, maximum)) as rows:
            async for value, _ in rows:
                if result is missing or value > result:
                    result = value
        return default if result is missing else result

    async def median(self, key=None, *, maximum=10000):
        from statistics import median
        values = []
        async with aclosing(self._selected(key, maximum)) as rows:
            async for value, _ in rows:
                values.append(value)
        return median(values) if values else None

    async def mode(self, key=None, *, maximum=10000):
        counts = await self.count_by(key, maximum=maximum)
        best = max(counts.values(), default=0)
        return Collection(value for value, count in counts.items() if count == best)

    def duplicates(self, key=None, *, maximum=10000):
        _limit(maximum, 1000000)
        async def generate():
            seen = set()
            async with aclosing(self._selected(key, maximum)) as rows:
                async for marker, item in rows:
                    if marker in seen:
                        yield item
                    else:
                        seen.add(marker)
        return AsyncCollection(generate())

    def sort_by(self, key=None, *, descending=False, maximum=10000):
        _limit(maximum, 1000000)
        if type(descending) is not bool:
            raise ValueError("Invalid sort direction")
        async def generate():
            values = []
            async with aclosing(self._selected(key, maximum)) as rows:
                async for pair in rows:
                    values.append(pair)
            values.sort(key=lambda pair: pair[0], reverse=descending)
            for _, item in values:
                yield item
        return AsyncCollection(generate())

    def reverse(self, *, maximum=10000):
        _limit(maximum, 1000000)
        async def generate():
            items = await self.collect(maximum=maximum)
            for item in reversed(items.all()):
                yield item
        return AsyncCollection(generate())

    def pairwise(self):
        async def generate():
            async with aclosing(aiter(self)) as rows:
                try:
                    previous = await anext(rows)
                except StopAsyncIteration:
                    return
                async for item in rows:
                    yield previous, item
                    previous = item
        return AsyncCollection(generate())

    def sliding(self, size, step=1):
        from collections import deque
        _limit(size, 10000)
        _limit(step, 1000000)
        async def generate():
            window = deque(maxlen=size)
            index = 0
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    window.append(item)
                    index += 1
                    if index >= size and (index-size) % step == 0:
                        yield tuple(window)
        return AsyncCollection(generate())

    def flat_map(self, callback, *, maximum_per_item=10000):
        if not callable(callback):
            raise TypeError("Expected callback")
        _limit(maximum_per_item, 1000000)
        async def generate():
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    result = await _call(callback, item)
                    if isinstance(result, (str, bytes, dict)):
                        raise TypeError("Expected iterable records")
                    async with aclosing(_source(result)) as children:
                        index = 0
                        async for child in children:
                            index += 1
                            if index > maximum_per_item:
                                raise ValueError("Flat map output exceeds budget")
                            yield child
        return AsyncCollection(generate())


    def concat(self,other):
        async def generate():
            async with aclosing(aiter(self)) as rows:
                async for item in rows:yield item
            async with aclosing(_source(other)) as rows:
                async for item in rows:yield item
        return AsyncCollection(generate())

    def zip(self,other,*,strict=False):
        if type(strict) is not bool:raise ValueError("Invalid zip policy")
        sentinel=object()
        async def generate():
            async with aclosing(aiter(self)) as left, aclosing(_source(other)) as right:
                while True:
                    a=await anext(left,sentinel)
                    if a is sentinel and not strict:return
                    b=await anext(right,sentinel)
                    if a is sentinel or b is sentinel:
                        if strict and a is not b:raise ValueError("Collection lengths differ")
                        return
                    yield a,b
        return AsyncCollection(generate())

    def zip_longest(self,other,*,fill=None):
        sentinel=object()
        async def generate():
            async with aclosing(aiter(self)) as left, aclosing(_source(other)) as right:
                while True:
                    a=await anext(left,sentinel);b=await anext(right,sentinel)
                    if a is sentinel and b is sentinel:return
                    yield (fill if a is sentinel else a,fill if b is sentinel else b)
        return AsyncCollection(generate())

    def interleave(self,other):
        sentinel=object()
        async def generate():
            async with aclosing(aiter(self)) as left, aclosing(_source(other)) as right:
                while True:
                    a=await anext(left,sentinel)
                    if a is not sentinel:yield a
                    b=await anext(right,sentinel)
                    if b is not sentinel:yield b
                    if a is sentinel and b is sentinel:return
        return AsyncCollection(generate())

    def chunk_while(self,predicate,*,maximum_chunk=10000):
        if not callable(predicate):raise TypeError("Expected predicate")
        _limit(maximum_chunk,100000)
        async def generate():
            batch=[]
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    if batch and not await _predicate(lambda value:predicate(batch[-1],value),item):
                        yield tuple(batch);batch=[]
                    if len(batch)>=maximum_chunk:raise ValueError("Chunk budget exceeded")
                    batch.append(item)
                if batch:yield tuple(batch)
        return AsyncCollection(generate())

    def take_last(self,count,*,maximum=1000000):
        from collections import deque
        _limit(count,100000);_limit(maximum,1000000)
        async def generate():
            tail=deque(maxlen=count);seen=0
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    seen+=1
                    if seen>maximum:raise ValueError("Collection exceeds budget")
                    tail.append(item)
            for item in tail:yield item
        return AsyncCollection(generate())

    def skip_last(self,count):
        from collections import deque
        if type(count) is not int or not 0<=count<=100000:raise ValueError("Invalid skip count")
        async def generate():
            pending=deque()
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    pending.append(item)
                    if len(pending)>count:yield pending.popleft()
        return AsyncCollection(generate())

    def pad(self,count,value=None):
        if type(count) is not int or not 0<=count<=1000000:raise ValueError("Invalid pad count")
        async def generate():
            seen=0
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    seen+=1;yield item
            for _ in range(max(0,count-seen)):yield value
        return AsyncCollection(generate())

    async def combine(self,values,*,maximum=10000):
        _limit(maximum,1000000)
        result={}
        async with aclosing(aiter(self.zip(values,strict=True))) as rows:
            async for key,value in rows:
                if len(result)>=maximum:raise ValueError("Collection exceeds budget")
                if key in result:raise ValueError("Duplicate key")
                result[key]=value
        return result

    async def join(self,separator=",",*,maximum=10000,max_bytes=1048576):
        if not isinstance(separator,str) or len(separator.encode("utf-8"))>1024:raise ValueError("Invalid separator")
        _limit(maximum,1000000);_limit(max_bytes,16777216)
        total=0;parts=[];sep=len(separator.encode("utf-8"))
        async with aclosing(aiter(self)) as rows:
            async for item in rows:
                if len(parts)>=maximum or not isinstance(item,str):raise ValueError("Invalid join item or budget")
                total+=len(item.encode("utf-8"))+(sep if parts else 0)
                if total>max_bytes:raise ValueError("Join byte budget exceeded")
                parts.append(item)
        return separator.join(parts)

    async def _set_keys(self,key,maximum):
        _limit(maximum,1000000)
        if key is not None and not callable(key):raise TypeError("Expected key callback")
        result={}
        count=0
        async with aclosing(aiter(self)) as rows:
            async for item in rows:
                count+=1
                if count>maximum:raise ValueError("Collection exceeds budget")
                identity=item if key is None else await _call(key,item)
                result.setdefault(identity,item)
        return result

    def intersection(self,other,*,key=None,maximum=10000):
        """Distinct matching values, in left-hand encounter order."""
        async def generate():
            right=await AsyncCollection(other)._set_keys(key,maximum)
            left=await self._set_keys(key,maximum)
            for k,v in left.items():
                if k in right:yield v
        return AsyncCollection(generate())

    def difference(self,other,*,key=None,maximum=10000):
        async def generate():
            right=await AsyncCollection(other)._set_keys(key,maximum)
            left=await self._set_keys(key,maximum)
            for k,v in left.items():
                if k not in right:yield v
        return AsyncCollection(generate())

    def union(self,other,*,key=None,maximum=10000):
        async def generate():
            left=await self._set_keys(key,maximum)
            right=await AsyncCollection(other)._set_keys(key,maximum)
            left.update({k:v for k,v in right.items() if k not in left})
            if len(left)>maximum:raise ValueError("Union exceeds budget")
            for item in left.values():yield item
        return AsyncCollection(generate())

    def symmetric_difference(self,other,*,key=None,maximum=10000):
        async def generate():
            left=await self._set_keys(key,maximum)
            right=await AsyncCollection(other)._set_keys(key,maximum)
            count=sum(k not in right for k in left)+sum(k not in left for k in right)
            if count>maximum:raise ValueError("Difference exceeds budget")
            for k,v in left.items():
                if k not in right:yield v
            for k,v in right.items():
                if k not in left:yield v
        return AsyncCollection(generate())

    def merge_sorted(self,other,*,key=None,descending=False):
        """Stable lazy merge, with one buffered item per input and order checks."""
        if key is not None and not callable(key):raise TypeError("Expected key callback")
        if type(descending) is not bool:raise ValueError("Invalid sort direction")
        missing=object()
        async def generate():
            previous=[missing,missing]
            async def advance(rows,side):
                value=await anext(rows,missing)
                if value is missing:return missing,missing
                k=value if key is None else await _call(key,value)
                prior=previous[side]
                if prior is not missing and (prior<k if descending else k<prior):
                    raise ValueError("Unsorted merge input")
                previous[side]=k
                return value,k
            async with aclosing(aiter(self)) as left,aclosing(_source(other)) as right:
                a,ak=await advance(left,0);b,bk=await advance(right,1)
                while a is not missing or b is not missing:
                    if b is missing or a is not missing and not (ak<bk if descending else bk<ak):
                        yield a
                        a,ak=await advance(left,0)
                    else:
                        yield b
                        b,bk=await advance(right,1)
        return AsyncCollection(generate())

    def chunk_by(self,key,*,maximum_chunk=10000):
        if not callable(key):raise TypeError("Expected key callback")
        _limit(maximum_chunk,100000)
        async def generate():
            batch=[];previous=None
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    k=await _call(key,item)
                    if batch and k!=previous:
                        yield previous,tuple(batch);batch=[]
                    if len(batch)>=maximum_chunk:raise ValueError("Chunk budget exceeded")
                    batch.append(item);previous=k
                if batch:yield previous,tuple(batch)
        return AsyncCollection(generate())

    async def map_with_keys(self,callback,*,maximum=10000):
        if not callable(callback):raise TypeError("Expected callback")
        _limit(maximum,1000000)
        result={};count=0
        async with aclosing(aiter(self)) as rows:
            async for item in rows:
                count+=1
                if count>maximum:raise ValueError("Collection exceeds budget")
                pair=await _call(callback,item)
                if not isinstance(pair,(list,tuple)) or len(pair)!=2:raise ValueError("Expected key/value pair")
                k,v=pair
                if k in result:raise ValueError("Duplicate mapped key")
                result[k]=v
        return result

    async def map_to_groups(self,callback,*,maximum=10000):
        if not callable(callback):raise TypeError("Expected callback")
        _limit(maximum,1000000)
        result={};count=0
        async with aclosing(aiter(self)) as rows:
            async for item in rows:
                count+=1
                if count>maximum:raise ValueError("Collection exceeds budget")
                pair=await _call(callback,item)
                if not isinstance(pair,(tuple,list)) or len(pair)!=2:raise ValueError("Expected key/value pair")
                k,v=pair
                result.setdefault(k,[]).append(v)
        return result

    async def partition_map(self,callback,*,maximum=10000):
        if not callable(callback):raise TypeError("Expected callback")
        _limit(maximum,1000000)
        yes=[];no=[]
        async with aclosing(aiter(self)) as rows:
            async for item in rows:
                if len(yes)+len(no)>=maximum:raise ValueError("Collection exceeds budget")
                pair=await _call(callback,item)
                if not isinstance(pair,(list,tuple)) or len(pair)!=2 or type(pair[0]) is not bool:
                    raise ValueError("Expected boolean and mapped value")
                (yes if pair[0] else no).append(pair[1])
        return yes,no

    async def reduce_while(self,callback,initial,*,maximum=10000):
        """Stop when callback returns (False, final_value)."""
        if not callable(callback):raise TypeError("Expected callback")
        _limit(maximum,1000000)
        result=initial;count=0
        async with aclosing(aiter(self)) as rows:
            async for item in rows:
                count+=1
                if count>maximum:raise ValueError("Collection exceeds budget")
                step=await _call(callback,result,item)
                if not isinstance(step,(tuple,list)) or len(step)!=2 or type(step[0]) is not bool:
                    raise ValueError("Expected continuation flag and accumulator")
                proceed,result=step
                if not proceed:break
        return result

    def map_indexed(self,callback,**options):
        """Map with (index, value) arguments and ordered concurrency."""
        if not callable(callback):raise TypeError("Expected callback")
        async def apply(pair):return await _call(callback,*pair)
        return self.enumerate().map(apply,**options)

    def filter_indexed(self,predicate,**options):
        if not callable(predicate):raise TypeError("Expected predicate")
        async def check(pair):
            result=await _call(predicate,*pair)
            if type(result) is not bool:raise TypeError("Expected boolean predicate result")
            return result
        return self.enumerate().filter(check,**options).map(lambda pair:pair[1])

    def nth(self,step,offset=0):
        _limit(step,1000000)
        if type(offset) is not int or not 0<=offset<=1000000:raise ValueError("Invalid offset")
        async def generate():
            async with aclosing(aiter(self)) as rows:
                index=0
                async for item in rows:
                    if index>=offset and (index-offset)%step==0:yield item
                    index+=1
        return AsyncCollection(generate())

    def intersperse(self,separator):
        async def generate():
            first=True
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    if not first:yield separator
                    first=False
                    yield item
        return AsyncCollection(generate())

    def take_until(self,predicate):
        if not callable(predicate):raise TypeError("Expected predicate")
        async def inverse(item):return not await _predicate(predicate,item)
        return self.take_while(inverse)

    def skip_until(self,predicate):
        if not callable(predicate):raise TypeError("Expected predicate")
        async def inverse(item):return not await _predicate(predicate,item)
        return self.skip_while(inverse)

    async def contains_strict(self,value,*,maximum=10000):
        return await self.any(lambda item:type(item) is type(value) and item==value,maximum=maximum)

    async def count_where(self,predicate,*,maximum=10000):
        if not callable(predicate):raise TypeError("Expected predicate")
        async def count(total,item):return total+int(await _predicate(predicate,item))
        return await self.reduce(count,0,maximum=maximum)

    async def search(self,predicate,*,default=None,maximum=10000):
        """Return the zero-based index of the first matching value."""
        if not callable(predicate):raise TypeError("Expected predicate")
        async def check(pair):return await _predicate(predicate,pair[1])
        found=await self.enumerate().first(check,maximum=maximum)
        return default if found is None else found[0]

    def ensure(self,*types):
        """Lazily require every consumed value to match one expected type."""
        if not types or any(not isinstance(t,type) for t in types):raise TypeError("Expected types")
        async def generate():
            async with aclosing(aiter(self)) as rows:
                async for item in rows:
                    if not isinstance(item,types):raise TypeError("Unexpected collection item type")
                    yield item
        return AsyncCollection(generate())


    async def reduce_by(self,key,callback,initial,*,maximum=10000,maximum_groups=1000):
        """Reduce each group independently without retaining its input rows."""
        from copy import deepcopy
        if not callable(key) or not callable(callback):raise TypeError("Expected callbacks")
        _limit(maximum,1000000)
        _limit(maximum_groups,10000)
        groups={}
        async with aclosing(aiter(self)) as rows:
            count=0
            async for item in rows:
                count+=1
                if count>maximum:raise ValueError("Collection budget exceeded")
                name=await _call(key,item)
                if name not in groups:
                    if len(groups)>=maximum_groups:raise ValueError("Group budget exceeded")
                    groups[name]=deepcopy(initial)
                groups[name]=await _call(callback,groups[name],item)
        return groups

async def _predicate(predicate,item):
    result=await _call(predicate,item)
    if type(result) is not bool:raise TypeError("Expected boolean predicate result")
    return result


def collect_async(items):
    return AsyncCollection(items)
