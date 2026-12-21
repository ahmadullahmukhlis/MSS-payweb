from itertools import islice

def chunks(iterable, size: int, *, strict=False):
    if type(size) is not int or not 1<=size<=100000: raise ValueError('Invalid batch size')
    iterator=iter(iterable)
    while True:
        batch=tuple(islice(iterator,size))
        if not batch: return
        if strict and len(batch)!=size: raise ValueError('Incomplete batch')
        yield batch

def indexed_chunks(iterable, size, *, start=0):
    if type(start) is not int or start < 0:
        raise ValueError("Invalid start index")
    yield from enumerate(chunks(iterable, size), start)

def chunk_offsets(iterable, size, *, start=0):
    if type(start) is not int or start < 0:
        raise ValueError("Invalid offset")
    for batch in chunks(iterable, size):
        yield start, batch
        start += len(batch)

def padded_chunks(iterable, size, *, fill=None):
    for batch in chunks(iterable, size):
        yield batch + (fill,) * (size - len(batch))

def map_chunks(iterable, size, callback):
    if not callable(callback):
        raise TypeError("Expected callback")
    for batch in chunks(iterable, size):
        yield callback(batch)

def filter_chunks(iterable, size, predicate):
    if not callable(predicate):
        raise TypeError("Expected predicate")
    for batch in chunks(iterable, size):
        outcome = predicate(batch)
        if type(outcome) is not bool:
            raise TypeError("Expected boolean predicate")
        if outcome:
            yield batch

def reduce_chunks(iterable, size, reducer, initial):
    if not callable(reducer):
        raise TypeError("Expected reducer")
    for batch in chunks(iterable, size):
        initial = reducer(initial, batch)
    return initial

def resume_chunks(iterable, size, offset):
    if type(offset) is not int or offset < 0:
        raise ValueError("Invalid checkpoint")
    return chunk_offsets(islice(iterable, offset, None), size, start=offset)

def bounded_chunks(iterable, size, maximum):
    if type(maximum) is not int or not 0 <= maximum <= 1000000:
        raise ValueError("Invalid item budget")
    consumed = 0
    for batch in chunks(iterable, size):
        consumed += len(batch)
        if consumed > maximum:
            raise ValueError("Item budget exceeded")
        yield batch

def partition_chunks(iterable, size, predicate):
    if not callable(predicate):
        raise TypeError("Expected predicate")
    for batch in chunks(iterable, size):
        yes, no = [], []
        for item in batch:
            match = predicate(item)
            if type(match) is not bool:
                raise TypeError("Expected boolean predicate")
            (yes if match else no).append(item)
        yield tuple(yes), tuple(no)

def chunk_checkpoints(iterable, size, *, start=0):
    for offset, batch in chunk_offsets(iterable, size, start=start):
        yield batch, offset + len(batch)
