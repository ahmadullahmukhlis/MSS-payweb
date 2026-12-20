import re

def vary_names(value):
    if not isinstance(value,str) or len(value)>8192:
        raise ValueError("Invalid Vary")
    if not value.strip():
        return ()
    names=tuple(sorted(set(x.strip().lower() for x in value.split(","))))
    if any(not re.fullmatch(r"[!#$%&'*+.^_`|~0-9a-z-]+",x) for x in names):
        raise ValueError("Invalid field")
    return ("*",) if "*" in names else names

def merge_vary(left,right):
    return ", ".join(vary_names(",".join(x for x in (left,right) if x.strip())))

def varies_on(value,name):
    names=vary_names(value)
    target=vary_names(name)
    if len(target)!=1 or target==("*",):
        raise ValueError("Expected field name")
    return "*" in names or target[0] in names

def vary_cacheable(value):
    return "*" not in vary_names(value)

def remove_vary(value,name):
    names=vary_names(value)
    target=vary_names(name)
    if len(target)!=1 or target==("*",):
        raise ValueError("Expected field name")
    return ", ".join(n for n in names if n!=target[0])
