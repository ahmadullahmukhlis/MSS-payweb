from itertools import islice
from pyweb.collections import Collection

def bounded_batches(items,*,size=100,maximum=10000):
    """Yield independent collections with a total consumption limit."""
    if type(size) is not int or not 1<=size<=10000 or type(maximum) is not int or not 0<=maximum<=1000000 or isinstance(items,(str,bytes,dict)):
        raise ValueError("Invalid batch limits")
    iterator=iter(items)
    remaining=maximum
    while remaining:
        batch=list(islice(iterator,min(size,remaining)))
        if not batch:return
        remaining-=len(batch)
        yield Collection(batch)
    sentinel=object()
    if next(iterator,sentinel) is not sentinel:raise ValueError("Collection item budget exceeded")
