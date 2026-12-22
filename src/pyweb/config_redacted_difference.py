from collections.abc import Mapping

def _flat(data,prefix=()):
    result={}
    for key,value in data.items():
        if not isinstance(key,str): raise TypeError('Expected string key')
        path=prefix+(key,)
        if isinstance(value,Mapping) and value: result.update(_flat(value,path))
        else: result[path]=value
    return result

def config_added(before,after):
    return sorted(_flat(after).keys()-_flat(before).keys())


def config_removed(before,after):
    return config_added(after,before)


def config_changed(before,after):
    a,b=_flat(before),_flat(after)
    return sorted(k for k in a.keys()&b.keys() if a[k]!=b[k] or type(a[k]) is not type(b[k]))


def config_unchanged(before,after):
    a,b=_flat(before),_flat(after)
    return sorted((a.keys()&b.keys())-set(config_changed(before,after)))


def config_diff(before,after):
    return {'added':config_added(before,after),'removed':config_removed(before,after),'changed':config_changed(before,after)}


def config_diff_count(before,after):
    return sum(map(len,config_diff(before,after).values()))


def config_equal(before,after):
    return config_diff_count(before,after)==0


def config_diff_under(before,after,prefix):
    prefix=tuple(prefix)
    return {k:[p for p in v if p[:len(prefix)]==prefix] for k,v in config_diff(before,after).items()}


def config_require_unchanged(before,after,paths):
    changed=set().union(*config_diff(before,after).values())
    if changed.intersection(map(tuple,paths)): raise ValueError('Protected configuration changed')


def config_diff_groups(before,after):
    return sorted({p[0] for paths in config_diff(before,after).values() for p in paths})
