from dataclasses import dataclass
@dataclass(frozen=True)
class SortField:
    name:str
    descending:bool=False

def parse_sort(value, allowed, *, maximum=10, default=''):
    if not isinstance(value,str) or type(maximum) is not int or maximum<1: raise ValueError("Invalid sort")
    if not isinstance(default,str):raise ValueError("Invalid default sort")
    if not value.strip():value=default
    if len(value)>8192:raise ValueError("Sort exceeds budget")
    if not value.strip(): return ()
    tokens=value.split(",",maximum)
    if len(tokens)>maximum: raise ValueError("Too many sort fields")
    result=[]
    seen=set()
    for token in tokens:
        token=token.strip()
        desc=token.startswith("-")
        name=token[1:] if desc else token
        if not name or name not in allowed or name in seen: raise ValueError("Invalid sort field")
        seen.add(name)
        result.append(SortField(name,desc))
    return tuple(result)
