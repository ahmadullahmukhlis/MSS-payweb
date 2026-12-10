from collections.abc import Mapping
from .inertia import key
def project_props(record,fields):
    if not isinstance(record,Mapping):raise TypeError("Mapping required")
    names=tuple(fields)
    if len(set(names))!=len(names) or any(not key(name) for name in names):raise ValueError("Invalid projection")
    return {name:record[name] for name in names}
