"""Assert exact or subsequence cache interactions without logging cached values."""
from itertools import islice
from .testing_cache_recording_adapter import RecordingCache

def assert_cache_sequence(cache,expected,*,exact=True,maximum=1000):
    if not isinstance(cache,RecordingCache) or type(exact) is not bool or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid cache assertion policy")
    rows=list(islice(expected,maximum+1))
    if len(rows)>maximum:
        raise ValueError("Expected sequence exceeds limit")
    for row in rows:
        if not isinstance(row,(list,tuple)) or len(row)!=2 or row[0] not in ("get","put","forget") or not isinstance(row[1],str):
            raise ValueError("Invalid expected operation")
    actual=tuple(cache.operations)
    wanted=tuple(tuple(row) for row in rows)
    if exact:
        matched=actual==wanted
    else:
        index=0
        for op in actual:
            if index<len(wanted) and op==wanted[index]:
                index+=1
        matched=index==len(wanted)
    if not matched:
        raise AssertionError("Unexpected cache operation sequence")
    return len(wanted)


def cache_trace_rows(cache,*,maximum=1000):
    if not isinstance(cache,RecordingCache) or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid trace policy')
    rows=cache.snapshot()
    if len(rows)>maximum: raise ValueError('Trace budget exceeded')
    return rows


def cache_trace_counts(cache):
    from collections import Counter
    return dict(Counter(cache_trace_rows(cache)))


def assert_cache_read_before_write(cache,key):
    rows=cache_trace_rows(cache);read=('get',key);write=('put',key)
    if read not in rows or write not in rows or rows.index(read)>=rows.index(write): raise AssertionError('Unexpected cache read/write order')
    return True


def assert_cache_no_writes(cache):
    if any(op=='put' for op,k in cache_trace_rows(cache)): raise AssertionError('Unexpected cache write')
    return True


def assert_cache_keys(cache,operation,expected):
    if operation not in ('get','put','forget'): raise ValueError('Invalid operation')
    if tuple(k for op,k in cache_trace_rows(cache) if op==operation)!=tuple(expected): raise AssertionError('Unexpected cache keys')
    return True


def assert_cache_max_operations(cache,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid budget')
    if len(cache_trace_rows(cache))>maximum: raise AssertionError('Cache operation budget exceeded')
    return True


def cache_trace_since(cache,checkpoint):
    cache_trace_rows(cache)
    return cache.since(checkpoint)


def assert_cache_trace_since(cache,checkpoint,expected):
    if cache_trace_since(cache,checkpoint)!=tuple(tuple(v) for v in expected): raise AssertionError('Unexpected cache trace')
    return True


def cache_trace_report(cache):
    from collections import Counter
    rows=cache_trace_rows(cache)
    return {'operations':len(rows),'counts':dict(Counter(op for op,k in rows)),'distinct_keys':len({k for op,k in rows})}


def assert_cache_untouched(cache,keys):
    wanted=set(keys)
    if any(k in wanted for op,k in cache_trace_rows(cache)): raise AssertionError('Protected cache key accessed')
    return True
