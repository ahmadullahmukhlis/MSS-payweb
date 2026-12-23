import re
from functools import total_ordering

_PATTERN=re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?')

def version_parse(value):
    m=_PATTERN.fullmatch(value)
    if not m: raise ValueError('Invalid semantic version')
    pre=tuple(m[4].split('.')) if m[4] else ()
    if any(x.isdigit() and len(x)>1 and x[0]=='0' for x in pre): raise ValueError('Invalid prerelease')
    return tuple(map(int,m.groups()[:3])),pre,tuple(m[5].split('.')) if m[5] else ()


def version_core(value):
    return version_parse(value)[0]


def version_prerelease(value):
    return version_parse(value)[1]


def version_build(value):
    return version_parse(value)[2]


def version_stable(value):
    return not version_prerelease(value)


def version_compare(a,b):
    def key(v):
        core,pre,_=version_parse(v)
        return core,not pre,tuple((0,int(x)) if x.isdigit() else (1,x) for x in pre)
    x,y=key(a),key(b)
    return (x>y)-(x<y)


def version_bump(value,part):
    a,b,c=version_core(value)
    if part=='major': return f'{a+1}.0.0'
    if part=='minor': return f'{a}.{b+1}.0'
    if part=='patch': return f'{a}.{b}.{c+1}'
    raise ValueError('Invalid bump')


def version_without_build(value):
    version_parse(value)
    return value.split('+',1)[0]


def version_sort(values):
    from functools import cmp_to_key
    return sorted(values,key=cmp_to_key(version_compare))


def version_in_range(value,minimum,maximum):
    return version_compare(value,minimum)>=0 and version_compare(value,maximum)<0


def version_without_prerelease(value):
    core,_,_=version_parse(value)
    return ".".join(map(str,core))

def version_with_build(value,*identifiers):
    base=version_without_build(value)
    result=base+"+"+".".join(identifiers)
    version_parse(result)
    return result

def version_with_prerelease(value,*identifiers):
    base=version_without_prerelease(value)
    result=base+"-"+".".join(identifiers)
    version_parse(result)
    return result

def version_latest(values,*,stable_only=False):
    from functools import cmp_to_key
    if type(stable_only) is not bool:
        raise TypeError("Expected boolean policy")
    candidates=[v for v in values if (version_stable(v) or not stable_only)]
    return max(candidates,key=cmp_to_key(version_compare),default=None)

def version_earliest(values,*,stable_only=False):
    from functools import cmp_to_key
    if type(stable_only) is not bool:
        raise TypeError("Expected boolean policy")
    candidates=[v for v in values if (version_stable(v) or not stable_only)]
    return min(candidates,key=cmp_to_key(version_compare),default=None)

def version_compatible_caret(value,minimum):
    major,minor,patch=version_core(minimum)
    upper=f"{major+1}.0.0" if major else (f"0.{minor+1}.0" if minor else f"0.0.{patch+1}")
    if version_prerelease(value) and version_core(value)!=version_core(minimum):
        return False
    return version_in_range(value,minimum,upper)

def version_compatible_tilde(value,minimum):
    major,minor,_=version_core(minimum)
    if version_prerelease(value) and version_core(value)!=version_core(minimum):
        return False
    return version_in_range(value,minimum,f"{major}.{minor+1}.0")

def version_change_type(before,after):
    a,b=version_core(before),version_core(after)
    if version_compare(before,after)>0:
        return "downgrade"
    for index,part in enumerate(("major","minor","patch")):
        if a[index]!=b[index]:
            return part
    return "prerelease" if version_compare(before,after)!=0 else "unchanged"

def version_select_range(values,minimum,maximum,*,stable_only=False):
    if type(stable_only) is not bool or version_compare(minimum,maximum)>=0:
        raise ValueError("Invalid range policy")
    return version_sort(v for v in values if version_in_range(v,minimum,maximum) and (not stable_only or version_stable(v)))

def version_next_prerelease(value,label="rc"):
    import re
    if not isinstance(label,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]*",label):
        raise ValueError("Invalid prerelease label")
    _,pre,_=version_parse(value)
    number=int(pre[1])+1 if len(pre)==2 and pre[0]==label and pre[1].isdigit() else 1
    return version_with_prerelease(value,label,str(number))
