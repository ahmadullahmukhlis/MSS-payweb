"""ASCII DNS hostname configuration (not IP address or URL validation)."""
import re
_LABEL=re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",re.ASCII)
def hostname(value):
    if not isinstance(value,str) or not 1<=len(value)<=253 or not value.isascii(): raise ValueError("Invalid hostname")
    name=value.lower()
    if not all(_LABEL.fullmatch(label) for label in name.split(".")) or name.split(".")[-1].isdigit(): raise ValueError("Invalid hostname")
    return name
def host_labels(value): return tuple(hostname(value).split("."))
def host_depth(value): return len(host_labels(value))
def host_parent(value):
    parts=host_labels(value)
    return ".".join(parts[1:]) if len(parts)>1 else None
def host_under(value,parent,*,inclusive=False):
    name,root=map(hostname,(value,parent))
    return name.endswith("."+root) or (inclusive and name==root)
def host_child(parent,label):
    if not isinstance(label,str) or "." in label: raise ValueError("Expected single label")
    return hostname(label+"."+hostname(parent))
def host_relative(value,parent):
    name,root=map(hostname,(value,parent))
    if name==root: return ""
    if not host_under(name,root): raise ValueError("Host outside parent")
    return name[:-(len(root)+1)]
def host_allowed(value,allowed):
    from itertools import islice
    rows=tuple(islice(allowed,1001))
    if len(rows)>1000: raise ValueError("Host policy too large")
    return hostname(value) in tuple(map(hostname,rows))
def host_common_parent(left,right):
    a,b=map(host_labels,(left,right)); result=[]
    for x,y in zip(reversed(a),reversed(b)):
        if x!=y: break
        result.append(x)
    return ".".join(reversed(result)) or None
def host_fields(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid fields")
    return {k:hostname(v) for k,v in values.items()}
