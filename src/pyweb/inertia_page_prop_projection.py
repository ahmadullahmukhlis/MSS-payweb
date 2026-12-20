from collections.abc import Mapping
from itertools import islice
from .inertia import key
def project_props(record,fields,*,optional=(),maximum=128):
    if not isinstance(record,Mapping): raise TypeError("Mapping required")
    if type(maximum) is not int or not 1<=maximum<=1024 or isinstance(fields,str) or isinstance(optional,str): raise ValueError("Invalid projection")
    names=tuple(islice(fields,maximum+1))
    extras=tuple(islice(optional,maximum+1))
    if len(names)+len(extras)>maximum or any(not key(n) for n in names+extras) or len(set(names+extras))!=len(names)+len(extras): raise ValueError("Invalid projection")
    return {**{name:record[name] for name in names},**{name:record[name] for name in extras if name in record}}
