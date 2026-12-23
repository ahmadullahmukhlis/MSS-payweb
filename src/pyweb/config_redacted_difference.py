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

def config_path(path):
    if not isinstance(path,(tuple,list)) or not 1<=len(path)<=64 or any(not isinstance(k,str) or not k or len(k)>256 for k in path):raise ValueError('Invalid config path')
    return tuple(path)

def config_paths(paths):
    from itertools import islice
    if isinstance(paths,(str,bytes)):raise ValueError('Invalid path inventory')
    rows=tuple(config_path(p) for p in islice(paths,1001))
    if len(rows)>1000 or len(set(rows))!=len(rows):raise ValueError('Invalid path inventory')
    return rows

def config_protected_changes(before,after,prefixes):
    prefixes=config_paths(prefixes)
    return {kind:tuple(p for p in paths if any(p[:len(q)]==q or q[:len(p)]==p for q in prefixes)) for kind,paths in config_diff(before,after).items()}

def config_require_protected_prefixes(before,after,prefixes):
    report=config_protected_changes(before,after,prefixes)
    if any(report.values()):raise ValueError('Protected configuration changed')
    return report

def config_unapproved_changes(before,after,allowed):
    allowed=config_paths(allowed)
    return {kind:tuple(p for p in paths if not any(p[:len(q)]==q for q in allowed)) for kind,paths in config_diff(before,after).items()}

def config_require_approved_changes(before,after,allowed):
    report=config_unapproved_changes(before,after,allowed)
    if any(report.values()):raise ValueError('Unapproved configuration drift')
    return config_diff(before,after)

def config_drift_summary(before,after):
    diff=config_diff(before,after)
    return {'counts':{kind:len(paths) for kind,paths in diff.items()},'groups':tuple(config_diff_groups(before,after)),'total':sum(map(len,diff.values()))}

def config_drift_by_group(before,after):
    return {group:{k:len(v) for k,v in config_diff_under(before,after,[group]).items()} for group in config_diff_groups(before,after)}

def config_require_drift_budget(before,after,maximum):
    if type(maximum) is not int or maximum<0:raise ValueError('Invalid drift budget')
    report=config_drift_summary(before,after)
    if report['total']>maximum:raise ValueError('Configuration drift exceeds budget')
    return report

def config_required_path_report(data,paths):
    required=config_paths(paths);actual=_flat(data)
    return {'present':tuple(p for p in required if p in actual),'missing':tuple(p for p in required if p not in actual)}
