"""Materialize an explicit bounded iterable using existing collection APIs."""
from itertools import islice
from pyweb.collections import Collection

def collect_bounded(items,*,maximum=10000):
    if type(maximum) is not int or not 0<=maximum<=1000000 or isinstance(items,(str,bytes,dict)):
        raise ValueError("Invalid collection budget")
    values=list(islice(items,maximum+1))
    if len(values)>maximum:raise ValueError("Collection item budget exceeded")
    return Collection(values)
