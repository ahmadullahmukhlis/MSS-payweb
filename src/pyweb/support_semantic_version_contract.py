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
