import re
def parse_port(value, *, allow_zero=False):
    if type(allow_zero) is not bool:raise ValueError('Invalid zero port policy')
    if isinstance(value,str) and re.fullmatch(r"[0-9]{1,5}",value): value=int(value)
    if type(value) is not int or not (0 if allow_zero else 1)<=value<=65535:
        raise ValueError("Invalid port")
    return value

def port_range(start,end,*,maximum_count=1024):
    first,last=parse_port(start),parse_port(end)
    if type(maximum_count) is not int or maximum_count<1 or first>last or last-first+1>maximum_count:
        raise ValueError("Invalid port range")
    return range(first,last+1)


def parse_port_list(value,*,maximum=1024,allow_zero=False):
    if not isinstance(value,str) or len(value)>8192 or type(maximum) is not int or not 1<=maximum<=65535: raise ValueError('Invalid port list')
    rows=value.split(',',maximum) if value else []
    if len(rows)>maximum: raise ValueError('Port budget exceeded')
    ports=tuple(parse_port(v.strip(),allow_zero=allow_zero) for v in rows)
    if len(set(ports))!=len(ports): raise ValueError('Duplicate ports')
    return ports


def parse_port_spec(value,*,maximum=1024):
    if not isinstance(value,str) or len(value)>8192 or type(maximum) is not int or not 1<=maximum<=65535: raise ValueError('Invalid port specification')
    result=set()
    for item in value.split(','):
        parts=item.strip().split('-')
        if len(parts)==1: ports=(parse_port(parts[0]),)
        elif len(parts)==2: ports=port_range(*parts,maximum_count=maximum)
        else: raise ValueError('Invalid port interval')
        for p in ports:
            result.add(p)
            if len(result)>maximum: raise ValueError('Port budget exceeded')
    return tuple(sorted(result))


def format_port_spec(ports):
    from itertools import islice
    rows=tuple(islice(ports,65536))
    if len(rows)>65535: raise ValueError('Port count exceeded')
    rows=sorted(set(map(parse_port,rows)));groups=[]
    for port in rows:
        if groups and port==groups[-1][1]+1: groups[-1][1]=port
        else: groups.append([port,port])
    return ','.join(str(a) if a==b else f'{a}-{b}' for a,b in groups)


def port_allowed(port,spec):
    return parse_port(port) in parse_port_spec(spec,maximum=65535)


def require_port(port,spec):
    p=parse_port(port)
    if not port_allowed(p,spec): raise ValueError('Port not allowed')
    return p


def port_intersection(left,right):
    return tuple(sorted(set(parse_port_spec(left,maximum=65535))&set(parse_port_spec(right,maximum=65535))))


def port_exclusion(allowed,denied):
    return tuple(sorted(set(parse_port_spec(allowed,maximum=65535))-set(parse_port_spec(denied,maximum=65535))))


def port_fields(values,fields,*,distinct=False):
    if type(distinct) is not bool or not isinstance(values,dict) or not isinstance(fields,(list,tuple)) or len(fields)>1000: raise ValueError('Invalid port fields')
    result={k:parse_port(values[k]) for k in fields}
    if distinct and len(set(result.values()))!=len(result): raise ValueError('Port collision')
    return result


def port_collisions(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError('Invalid port bindings')
    groups={}
    for name,value in values.items(): groups.setdefault(parse_port(value),[]).append(name)
    return {p:tuple(names) for p,names in groups.items() if len(names)>1}


def allocate_ports(spec,*,used=(),count=1):
    from itertools import islice
    if type(count) is not int or not 1<=count<=1024: raise ValueError('Invalid allocation count')
    rows=tuple(islice(used,65536))
    if len(rows)>65535: raise ValueError('Used port budget exceeded')
    free=[p for p in parse_port_spec(spec,maximum=65535) if p not in set(map(parse_port,rows))]
    if len(free)<count: raise ValueError('Insufficient free ports')
    return tuple(free[:count])
