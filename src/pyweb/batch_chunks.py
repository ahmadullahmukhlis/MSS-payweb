from itertools import islice

def chunks(iterable, size: int, *, strict=False):
    if type(size) is not int or not 1<=size<=100000: raise ValueError('Invalid batch size')
    iterator=iter(iterable)
    while True:
        batch=tuple(islice(iterator,size))
        if not batch: return
        if strict and len(batch)!=size: raise ValueError('Incomplete batch')
        yield batch
