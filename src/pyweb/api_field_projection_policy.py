from itertools import islice
from collections.abc import Mapping
def _fields(values,limit):
    if isinstance(values,(str,bytes)):raise ValueError("Expected field selection")
    raw=tuple(islice(values,limit+1))
    if len(raw)>limit or any(not isinstance(v,str) or not 1<=len(v)<=200 for v in raw):raise ValueError("Invalid fields")
    return tuple(dict.fromkeys(raw))
def project(record,requested,*,allowed,required=(),strict=False):
    if not isinstance(record,Mapping) or type(strict) is not bool:raise ValueError("Invalid projection policy")
    allowed=frozenset(_fields(allowed,1000))
    required=_fields(required,100)
    requested=_fields(requested,100)
    if not set(required)<=allowed or not set(requested)<=allowed:raise ValueError("Invalid projection")
    fields=tuple(dict.fromkeys((*required,*requested)))
    if strict and any(name not in record for name in fields):raise ValueError("Missing projection field")
    return {name:record[name] for name in fields if name in record}
