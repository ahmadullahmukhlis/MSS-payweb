from collections.abc import Mapping

def apply_scopes(statement, registry, requested, *, maximum=20):
    if not isinstance(registry,Mapping) or not isinstance(requested,Mapping) or type(maximum) is not int or not 1<=maximum<=100 or len(requested)>maximum:
        raise ValueError("Invalid scope configuration")
    if any(name not in registry or not callable(registry[name]) for name in requested):
        raise ValueError("Unknown scope")
    from sqlalchemy.sql import Select
    from .orm_tools import sync_call
    for name,value in requested.items():
        statement=sync_call(registry[name],statement,value)
        if not isinstance(statement,Select):
            raise TypeError("Scope must return a statement")
    return statement
