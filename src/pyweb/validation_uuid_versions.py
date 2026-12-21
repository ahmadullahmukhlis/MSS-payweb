from uuid import UUID

def valid_uuid(value, *, versions=(4,), canonical=True):
    if not isinstance(value,str) or len(value)>64:
        return False
    try: parsed=UUID(value)
    except ValueError: return False
    return parsed.version in versions and (not canonical or str(parsed)==value)

def parse_uuid(value,*,versions=(4,),canonical=True):
    if type(canonical) is not bool or not isinstance(versions,(tuple,list,set,frozenset)) or not versions or any(type(n) is not int or not 1<=n<=8 for n in versions): raise ValueError('Invalid UUID policy')
    if not valid_uuid(value,versions=versions,canonical=canonical): raise ValueError('Invalid UUID')
    return UUID(value)

def canonical_uuid(value,*,versions=(4,)):
    return str(parse_uuid(value,versions=versions,canonical=False))

def uuid_version(value,*,versions=(1,2,3,4,5,6,7,8)):
    return parse_uuid(value,versions=versions).version

def uuid_bytes(value,*,versions=(4,)):
    return parse_uuid(value,versions=versions).bytes

def uuid_from_bytes(raw,*,versions=(4,)):
    if not isinstance(raw,bytes) or len(raw)!=16: raise ValueError('Invalid UUID bytes')
    return str(parse_uuid(str(UUID(bytes=raw)),versions=versions))

def uuid_batch(values,*,versions=(4,),maximum=1000,distinct=False):
    if type(maximum) is not int or not 1<=maximum<=10000 or type(distinct) is not bool or not isinstance(values,(tuple,list)) or len(values)>maximum: raise ValueError('Invalid UUID batch')
    rows=tuple(parse_uuid(value,versions=versions) for value in values)
    if distinct and len(set(rows))!=len(rows): raise ValueError('Duplicate UUID')
    return rows

def uuid_equal(left,right,*,versions=(4,)):
    return parse_uuid(left,versions=versions,canonical=False)==parse_uuid(right,versions=versions,canonical=False)

def uuid_invalid_indices(values,*,versions=(4,),maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000 or not isinstance(values,(tuple,list)) or len(values)>maximum: raise ValueError('Invalid UUID batch')
    return tuple(i for i,value in enumerate(values) if not valid_uuid(value,versions=versions))

def uuid_timestamp_v7(value):
    from datetime import datetime,timezone,timedelta
    u=parse_uuid(value,versions=(7,))
    return datetime(1970,1,1,tzinfo=timezone.utc)+timedelta(milliseconds=u.int>>80)

def uuid_report(value,*,versions=(4,)):
    u=parse_uuid(value,versions=versions,canonical=False)
    return {'canonical':str(u),'version':u.version,'hex':u.hex,'is_canonical':str(u)==value}

def uuid_hex(value,*,versions=(4,)):
    return parse_uuid(value,versions=versions).hex

def uuid_from_hex(value,*,versions=(4,)):
    import re
    if not isinstance(value,str) or not re.fullmatch(r'[0-9a-fA-F]{32}',value): raise ValueError('Invalid UUID hex')
    return str(parse_uuid(str(UUID(hex=value)),versions=versions))

def uuid_integer(value,*,versions=(4,)):
    return parse_uuid(value,versions=versions).int

def uuid_from_integer(value,*,versions=(4,)):
    if type(value) is not int or not 0<=value<2**128: raise ValueError('Invalid UUID integer')
    return str(parse_uuid(str(UUID(int=value)),versions=versions))

def uuid_unique(values,*,versions=(4,),maximum=1000):
    return tuple(str(u) for u in dict.fromkeys(uuid_batch(values,versions=versions,maximum=maximum)))

def uuid_duplicates(values,*,versions=(4,),maximum=1000):
    from collections import Counter
    return tuple(str(u) for u,n in Counter(uuid_batch(values,versions=versions,maximum=maximum)).items() if n>1)

def uuid_version_counts(values,*,versions=(1,2,3,4,5,6,7,8),maximum=1000):
    from collections import Counter
    return dict(Counter(u.version for u in uuid_batch(values,versions=versions,maximum=maximum)))

def uuid_inventory_diff(before,after,*,versions=(4,)):
    a,b=map(lambda rows:set(uuid_unique(rows,versions=versions)),(before,after))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b)),'retained':tuple(sorted(a&b))}

def uuid_sorted(values,*,versions=(4,),maximum=1000):
    return tuple(str(u) for u in sorted(uuid_batch(values,versions=versions,maximum=maximum)))

def uuid_require_inventory(values,expected,*,versions=(4,)):
    actual=uuid_unique(values,versions=versions);wanted=uuid_unique(expected,versions=versions)
    if set(actual)!=set(wanted): raise ValueError('UUID inventory mismatch')
    return actual
