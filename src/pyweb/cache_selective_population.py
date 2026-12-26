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
    from .orm_tools import sync_call
    if isinstance(keys,(str,bytes)):raise ValueError("Expected key inventory")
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
    loaded=sync_call(loader,missing)
    if not isinstance(loaded,dict) or set(loaded)!=set(missing):
        raise ValueError("Loader must return exactly missing keys")
    loaded=dict(loaded)
    decisions={}
    for key in missing:
        ttl=sync_call(ttl_for,key,loaded[key])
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


def ttl_ceiling(policy,maximum):
    fixed=ttl_fixed(maximum)
    if not callable(policy): raise TypeError('Expected policy')
    def choose(key,value):
        ttl=policy(key,value)
        if ttl is None:return None
        ttl_fixed(ttl)
        return min(ttl,fixed(key,value))
    return choose


def ttl_floor(policy,minimum):
    ttl_fixed(minimum)
    if not callable(policy): raise TypeError('Expected policy')
    def choose(key,value):
        ttl=policy(key,value)
        if ttl is None:return None
        ttl_fixed(ttl)
        return max(ttl,minimum)
    return choose


def ttl_if_key(predicate,ttl):
    if not callable(predicate): raise TypeError('Expected predicate')
    fixed=ttl_fixed(ttl)
    return lambda key,value:fixed(key,value) if predicate(key) is True else None


def ttl_first(*policies):
    if not 1<=len(policies)<=20 or any(not callable(v) for v in policies): raise ValueError('Invalid policies')
    def choose(key,value):
        for policy in policies:
            ttl=policy(key,value)
            if ttl is not None: ttl_fixed(ttl);return ttl
        return None
    return choose


def ttl_size_limit(policy,measure,maximum):
    if not callable(policy) or not callable(measure) or type(maximum) is not int or maximum<0: raise ValueError('Invalid size policy')
    def choose(key,value):
        size=measure(value)
        if type(size) is not int or size<0: raise ValueError('Invalid measured size')
        if size>maximum:return None
        ttl=policy(key,value)
        if ttl is not None:ttl_fixed(ttl)
        return ttl
    return choose


def population_validate(result):
    if not isinstance(result,PopulationResult) or not isinstance(result.values,dict): raise ValueError('Invalid population result')
    keys=(*result.hits,*result.stored,*result.bypassed)
    if len(keys)!=len(set(keys)) or set(keys)!=result.values.keys(): raise ValueError('Inconsistent result')
    return result


def population_merge(*results):
    if not 1<=len(results)<=32: raise ValueError('Invalid result count')
    values={};hits=[];stored=[];bypassed=[]
    for row in results:
        row=population_validate(row)
        if values.keys()&row.values.keys(): raise ValueError('Overlapping population')
        values.update(row.values);hits.extend(row.hits);stored.extend(row.stored);bypassed.extend(row.bypassed)
    return PopulationResult(values,tuple(hits),tuple(stored),tuple(bypassed))


def population_project(result,keys):
    row=population_validate(result)
    if not isinstance(keys,(list,tuple)) or not set(keys)<=row.values.keys() or len(keys)!=len(set(keys)): raise ValueError('Invalid selection')
    return PopulationResult({k:row.values[k] for k in keys},tuple(k for k in row.hits if k in keys),tuple(k for k in row.stored if k in keys),tuple(k for k in row.bypassed if k in keys))


def population_batches(cache,keys,loader,ttl_for,*,batch_size=100,maximum=1000):
    if type(batch_size) is not int or type(maximum) is not int or not 1<=batch_size<=maximum<=1000 or isinstance(keys,(str,bytes)): raise ValueError('Invalid budget')
    rows=tuple(islice(keys,maximum+1))
    if len(rows)>maximum or any(not isinstance(k,str) or not 1<=len(k)<=250 for k in rows): raise ValueError('Invalid keys')
    rows=tuple(dict.fromkeys(rows));parts=[selective_population(cache,rows[i:i+batch_size],loader,ttl_for,maximum=batch_size) for i in range(0,len(rows),batch_size)]
    return population_merge(*parts) if 1<=len(parts)<=32 else PopulationResult({},(),(),()) if not parts else PopulationResult({k:v for row in parts for k,v in row.values.items()},tuple(k for row in parts for k in row.hits),tuple(k for row in parts for k in row.stored),tuple(k for row in parts for k in row.bypassed))


def population_admission_report(result):
    row=population_validate(result);report=population_report(row);misses=len(row.stored)+len(row.bypassed)
    return {**report,'misses':misses,'admission_rate':len(row.stored)/misses if misses else None}
