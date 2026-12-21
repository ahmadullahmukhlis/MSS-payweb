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

def ttl_fixed(ttl):
    if type(ttl) is not int or not 1<=ttl<=2592000: raise ValueError('Invalid TTL')
    return lambda key,value:ttl

def ttl_non_null(ttl):
    fixed=ttl_fixed(ttl)
    return lambda key,value:None if value is None else fixed(key,value)

def ttl_by_value(predicate,ttl):
    if not callable(predicate): raise TypeError('Expected predicate')
    fixed=ttl_fixed(ttl)
    return lambda key,value:fixed(key,value) if predicate(value) is True else None

def ttl_by_key(mapping,*,default=None):
    if not isinstance(mapping,dict) or len(mapping)>1000 or any(not isinstance(k,str) or not k for k in mapping): raise ValueError('Invalid TTL map')
    for ttl in (*mapping.values(),default):
        if ttl is not None: ttl_fixed(ttl)
    rows=dict(mapping)
    return lambda key,value:rows.get(key,default)

def ttl_minimum(*policies):
    if not 1<=len(policies)<=20 or any(not callable(p) for p in policies): raise ValueError('Invalid policies')
    def resolve(key,value):
        values=[p(key,value) for p in policies]
        for ttl in values:
            if ttl is not None: ttl_fixed(ttl)
        return None if None in values else min(values)
    return resolve

def population_report(result):
    if not isinstance(result,PopulationResult): raise TypeError('Expected population result')
    return {'requested':len(result.values),'hits':len(result.hits),'stored':len(result.stored),'bypassed':len(result.bypassed)}

def population_misses(result):
    if not isinstance(result,PopulationResult): raise TypeError('Expected population result')
    return tuple(k for k in result.values if k not in result.hits)

def require_stored(result):
    if not isinstance(result,PopulationResult) or result.bypassed: raise ValueError('Population bypassed cache')
    return result

def population_ratio(result):
    report=population_report(result)
    return report['hits']/report['requested'] if report['requested'] else None

def warm_selected(cache,keys,loader,*,ttl=60,maximum=500):
    return selective_population(cache,keys,loader,ttl_fixed(ttl),maximum=maximum)
