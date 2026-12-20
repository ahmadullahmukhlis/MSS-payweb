"""Fetch missing values in bulk and apply explicit cache admission decisions."""
from dataclasses import dataclass
from itertools import islice

@dataclass(frozen=True)
class PopulationResult:
    values: dict
    hits: tuple
    stored: tuple
    bypassed: tuple

def selective_population(cache,keys,loader,ttl_for,*,maximum=500):
    if type(maximum) is not int or not 1<=maximum<=1000 or not callable(loader) or not callable(ttl_for):
        raise ValueError("Invalid population policy")
    raw=list(islice(keys,maximum+1))
    if len(raw)>maximum or any(not isinstance(k,str) or not 1<=len(k)<=250 for k in raw):
        raise ValueError("Invalid cache keys")
    names=tuple(dict.fromkeys(raw))
    sentinel=object()
    values={k:cache.get(k,sentinel) for k in names}
    hits=tuple(k for k in names if values[k] is not sentinel)
    missing=tuple(k for k in names if values[k] is sentinel)
    if not missing:
        return PopulationResult(values,hits,(),())
    loaded=loader(missing)
    if not isinstance(loaded,dict) or set(loaded)!=set(missing):
        raise ValueError("Loader must return exactly missing keys")
    decisions={}
    for key in missing:
        ttl=ttl_for(key,loaded[key])
        if ttl is not None and (type(ttl) is not int or not 1<=ttl<=2592000):
            raise ValueError("Invalid cache TTL")
        decisions[key]=ttl
    stored=[]
    bypassed=[]
    for key in missing:
        values[key]=loaded[key]
        if decisions[key] is None:
            bypassed.append(key)
        else:
            cache.put(key,loaded[key],decisions[key])
            stored.append(key)
    return PopulationResult(values,hits,tuple(stored),tuple(bypassed))
