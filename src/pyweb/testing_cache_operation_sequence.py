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
