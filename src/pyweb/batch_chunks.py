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


def weighted_chunks(iterable, weigh, maximum_weight, *, maximum_items=1000):
    """Split items into batches bounded by total positive integer weight and count."""
    if not callable(weigh) or type(maximum_weight) is not int or maximum_weight < 1:
        raise ValueError("Invalid weight policy")
    if type(maximum_items) is not int or not 1 <= maximum_items <= 100000:
        raise ValueError("Invalid item budget")
    batch, total = [], 0
    for item in iterable:
        weight = weigh(item)
        if type(weight) is not int or not 1 <= weight <= maximum_weight:
            raise ValueError("Invalid item weight")
        if batch and (total + weight > maximum_weight or len(batch) >= maximum_items):
            yield tuple(batch)
            batch, total = [], 0
        batch.append(item)
        total += weight
    if batch:
        yield tuple(batch)


def grouped_chunks(iterable, key, *, maximum_items=1000):
    """Group consecutive equal keys, splitting long groups into bounded batches."""
    if not callable(key) or type(maximum_items) is not int or not 1 <= maximum_items <= 100000:
        raise ValueError("Invalid group policy")
    batch, marker = [], None
    for item in iterable:
        current = key(item)
        if batch and (current != marker or len(batch) >= maximum_items):
            yield marker, tuple(batch)
            batch = []
        marker = current
        batch.append(item)
    if batch:
        yield marker, tuple(batch)


def flatten_chunks(batches, *, maximum_batch_size=100000):
    if type(maximum_batch_size) is not int or not 1 <= maximum_batch_size <= 100000:
        raise ValueError("Invalid batch size")
    for batch in batches:
        items = tuple(islice(batch, maximum_batch_size + 1))
        if len(items) > maximum_batch_size:
            raise ValueError("Batch exceeds budget")
        yield from items


def take_chunks(iterable, size, maximum_batches):
    if type(maximum_batches) is not int or not 0 <= maximum_batches <= 100000:
        raise ValueError("Invalid batch count")
    return islice(chunks(iterable, size), maximum_batches)


def chunk_pairs(iterable, size, *, strict=False):
    """Yield each batch with its preceding batch (None for the first)."""
    previous = None
    for batch in chunks(iterable, size, strict=strict):
        yield previous, batch
        previous = batch


def validate_chunks(iterable, size, predicate):
    """Reject invalid batches before yielding them."""
    if not callable(predicate):
        raise TypeError("Expected predicate")
    for batch in chunks(iterable, size):
        if predicate(batch) is not True:
            raise ValueError("Batch validation failed")
        yield batch


def scan_chunks(iterable, size, reducer, initial):
    if not callable(reducer):
        raise TypeError("Expected reducer")
    for batch in chunks(iterable, size):
        initial = reducer(initial, batch)
        yield initial


def chunk_summary(iterable, size, *, maximum_items=1000000):
    count = batch_count = last = 0
    for batch in bounded_chunks(iterable, size, maximum_items):
        count += len(batch)
        batch_count += 1
        last = len(batch)
    return {"items": count, "batches": batch_count, "last_batch_size": last}


def checkpointed_map(iterable, size, callback, *, start=0):
    if not callable(callback):
        raise TypeError("Expected callback")
    for offset, batch in chunk_offsets(iterable, size, start=start):
        yield callback(batch), offset + len(batch)


def process_until(iterable, size, callback, *, maximum_batches=1000):
    """Stop on an explicit False callback result and return consumed item count."""
    if not callable(callback) or type(maximum_batches) is not int or not 1 <= maximum_batches <= 100000:
        raise ValueError("Invalid processing policy")
    total = 0
    for index, batch in enumerate(chunks(iterable, size)):
        if index >= maximum_batches:
            raise ValueError("Batch budget exceeded")
        decision = callback(batch)
        if type(decision) is not bool:
            raise TypeError("Expected boolean callback result")
        total += len(batch)
        if not decision:
            break
    return total
