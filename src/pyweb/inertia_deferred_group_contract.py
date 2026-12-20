from .inertia import deferred,key
def deferred_group(group,loaders,*,max_props=32):
    if not key(group) or not isinstance(loaders,dict) or type(max_props) is not int or not 1<=max_props<=100 or not 1<=len(loaders)<=max_props:raise ValueError("Invalid deferred group")
    if any(not key(name) or not callable(loader) for name,loader in loaders.items()):raise ValueError("Invalid deferred loader")
    return {name:deferred(loader,group=group) for name,loader in loaders.items()}

def validate_groups(groups,*,max_total=100):
    if type(max_total) is not int or not 1<=max_total<=1000 or not isinstance(groups,dict) or not 1<=len(groups)<=32:raise ValueError("Invalid deferred groups")
    result={};seen=set()
    for group,loaders in groups.items():
        deferred_group(group,loaders,max_props=100)
        if seen.intersection(loaders):raise ValueError("Duplicate deferred prop")
        seen.update(loaders)
        if len(seen)>max_total:raise ValueError("Deferred prop budget exceeded")
        result[group]=dict(loaders)
    return result

def compose_groups(groups,*,max_total=100):
    return {name:prop for group,loaders in validate_groups(groups,max_total=max_total).items() for name,prop in deferred_group(group,loaders,max_props=100).items()}

def group_names(groups):
    return tuple(validate_groups(groups))

def group_inventory(groups):
    return {g:tuple(loaders) for g,loaders in validate_groups(groups).items()}

def prop_groups(groups):
    return {name:g for g,names in group_inventory(groups).items() for name in names}

def select_groups(groups,names):
    groups=validate_groups(groups)
    if not isinstance(names,(tuple,list)) or not names or len(set(names))!=len(names) or not set(names)<=groups.keys():raise ValueError("Invalid group selection")
    return {name:groups[name] for name in names}

def select_props(groups,names):
    groups=validate_groups(groups)
    if not isinstance(names,(tuple,list)) or not names or len(set(names))!=len(names) or not set(names)<=prop_groups(groups).keys():raise ValueError("Invalid prop selection")
    selected={g:{n:loaders[n] for n in names if n in loaders} for g,loaders in groups.items()}
    return {g:loaders for g,loaders in selected.items() if loaders}

def group_changes(previous,current):
    a=prop_groups(previous);b=prop_groups(current)
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"moved":tuple(sorted(n for n in a.keys()&b.keys() if a[n]!=b[n]))}

def group_report(groups):
    inventory=group_inventory(groups)
    return {"groups":inventory,"count":len(inventory),"props":sum(map(len,inventory.values()))}

def require_group_props(groups,required):
    from itertools import islice
    if isinstance(required,(str,bytes)):raise ValueError('Expected required prop inventory')
    required=tuple(islice(required,101))
    if len(required)>100 or any(not isinstance(name,str) or not key(name) for name in required):raise ValueError('Invalid required props')
    missing=set(required)-prop_groups(groups).keys()
    if missing:raise ValueError("Required deferred prop missing")
    return compose_groups(groups)
