from sqlalchemy import select
from contextlib import aclosing
from inspect import isawaitable

def _stream_options(size,scalars=False):
    if type(size) is not int or not 1<=size<=10000 or type(scalars) is not bool:raise ValueError("Invalid stream options")

def _row_budget(value):
    if type(value) is not int or not 0<=value<=100000:raise ValueError("Invalid row budget")
    return value

def stream_partitions(session, statement, *, size=100, scalars=False):
    _stream_options(size,scalars)
    result=session.execute(statement.execution_options(yield_per=size))
    try:
        view=result.scalars() if scalars else result
        for partition in view.partitions(size):
            yield tuple(partition)
    finally:
        result.close()

def each_partition(session,statement,callback,*,size=100,scalars=False):
    if not callable(callback):
        raise TypeError("Expected callback")
    from .orm_tools import sync_call
    count=0
    stream=stream_partitions(session,statement,size=size,scalars=scalars)
    try:
        for partition in stream:
            count+=len(partition)
            if sync_call(callback,partition) is False:
                break
        return count
    finally:
        stream.close()

def stream_values(session,statement,*,size=100):
    for part in stream_partitions(session,statement,size=size,scalars=True): yield from part

def stream_mappings(session,statement,*,size=100):
    _stream_options(size)
    result=session.execute(statement.execution_options(yield_per=size))
    try:
        for row in result.mappings():yield dict(row)
    finally:result.close()

def stream_take(session,statement,count,*,size=100):
    from itertools import islice
    _row_budget(count);_stream_options(size)
    stream=stream_values(session,statement,size=size)
    try: return tuple(islice(stream,count))
    finally: stream.close()

def stream_reduce(session,statement,callback,initial,*,size=100):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected callback")
    stream=stream_values(session,statement,size=size)
    try:
        for value in stream: initial=sync_call(callback,initial,value)
        return initial
    finally: stream.close()

def stream_map(session,statement,callback,*,size=100):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected callback")
    stream=stream_values(session,statement,size=size)
    try:
        for value in stream: yield sync_call(callback,value)
    finally: stream.close()

def stream_filter(session,statement,predicate,*,size=100):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError("Expected predicate")
    stream=stream_values(session,statement,size=size)
    try:
        for value in stream:
            decision=sync_call(predicate,value)
            if type(decision) is not bool: raise TypeError("Expected boolean")
            if decision: yield value
    finally: stream.close()

def stream_any(session,statement,predicate,*,size=100):
    stream=stream_filter(session,statement,predicate,size=size); marker=object()
    try: return next(stream,marker) is not marker
    finally: stream.close()

def stream_all(session,statement,predicate,*,size=100):
    from .orm_tools import sync_call
    if not callable(predicate): raise TypeError("Expected predicate")
    def reject(value):
        result=sync_call(predicate,value)
        if type(result) is not bool: raise TypeError("Expected boolean")
        return not result
    return not stream_any(session,statement,reject,size=size)

def stream_count(session,statement,*,size=100):
    return stream_reduce(session,statement,lambda count,value:count+1,0,size=size)

def stream_bounded_collect(session,statement,*,maximum=1000,size=100):
    from itertools import islice
    _row_budget(maximum);_stream_options(size)
    stream=stream_values(session,statement,size=size)
    try:
        result=tuple(islice(stream,maximum+1))
        if len(result)>maximum: raise ValueError("Stream exceeds budget")
        return result
    finally: stream.close()


def stream_group_reduce(session, statement, key, reducer, initial, *, size=100,
                        maximum_groups=1000, maximum_rows=100000):
    """Reduce SQL scalar results into groups without materializing all rows."""
    from .orm_tools import sync_call
    if not all(callable(callback) for callback in (key, reducer, initial)):
        raise TypeError("Expected key, reducer and initial callbacks")
    if type(maximum_groups) is not int or not 1 <= maximum_groups <= 100000:
        raise ValueError("Invalid group budget")
    if type(maximum_rows) is not int or not 1 <= maximum_rows <= 1000000:
        raise ValueError("Invalid row budget")
    groups = {}
    stream = stream_values(session, statement, size=size)
    try:
        for index, value in enumerate(stream, 1):
            if index > maximum_rows:
                raise ValueError("Row budget exceeded")
            group = sync_call(key, value)
            try:hash(group)
            except TypeError:raise ValueError("Unhashable group key") from None
            if group not in groups:
                if len(groups) >= maximum_groups:
                    raise ValueError("Group budget exceeded")
                groups[group] = sync_call(initial, group)
            groups[group] = sync_call(reducer, groups[group], value)
        return groups
    finally:
        stream.close()

async def async_stream_partitions(session,statement,*,size=100,scalars=False):
    """Stream SQLAlchemy async results without buffering the complete result."""
    from sqlalchemy.ext.asyncio import AsyncSession
    _stream_options(size,scalars)
    if not isinstance(session,AsyncSession):raise TypeError("Expected AsyncSession")
    result=await session.stream(statement.execution_options(yield_per=size))
    try:
        view=result.scalars() if scalars else result
        async for partition in view.partitions(size):yield tuple(partition)
    finally:await result.close()

async def async_stream_values(session,statement,*,size=100):
    async with aclosing(async_stream_partitions(session,statement,size=size,scalars=True)) as parts:
        async for partition in parts:
            for value in partition:yield value

async def async_each_partition(session,statement,callback,*,size=100,scalars=False):
    if not callable(callback):raise TypeError("Expected callback")
    count=0
    async with aclosing(async_stream_partitions(session,statement,size=size,scalars=scalars)) as parts:
        async for partition in parts:
            count+=len(partition)
            decision=callback(partition)
            if isawaitable(decision):decision=await decision
            if decision is False:break
    return count

async def async_stream_bounded_collect(session,statement,*,maximum=1000,size=100):
    _row_budget(maximum);_stream_options(size)
    rows=[]
    async with aclosing(async_stream_values(session,statement,size=size)) as values:
        async for value in values:
            if len(rows)>=maximum:raise ValueError("Stream exceeds budget")
            rows.append(value)
    return tuple(rows)
