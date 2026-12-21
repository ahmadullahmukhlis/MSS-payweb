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


def port_union(*specs):
    if not 1<=len(specs)<=32: raise ValueError('Invalid specifications')
    return tuple(sorted({p for spec in specs for p in parse_port_spec(spec,maximum=65535)}))


def port_spec_contains(outer,inner):
    return set(parse_port_spec(inner,maximum=65535))<=set(parse_port_spec(outer,maximum=65535))


def port_spec_report(spec):
    rows=parse_port_spec(spec,maximum=65535)
    return {'count':len(rows),'first':min(rows),'last':max(rows),'canonical':format_port_spec(rows)}


def port_service_mapping(values):
    if not isinstance(values,dict) or len(values)>1000 or any(not isinstance(k,str) or not k for k in values): raise ValueError('Invalid service mapping')
    return {k:parse_port(v) for k,v in values.items()}


def port_service_conflicts(values):
    rows=port_service_mapping(values);groups={}
    for k,v in rows.items(): groups.setdefault(v,[]).append(k)
    return {k:tuple(v) for k,v in groups.items() if len(v)>1}


def require_unique_service_ports(values):
    rows=port_service_mapping(values)
    if port_service_conflicts(rows): raise ValueError('Conflicting service ports')
    return rows


def port_assign_services(names,spec,*,used=()):
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=1000 or any(not isinstance(k,str) or not k for k in names) or len(set(names))!=len(names): raise ValueError('Invalid services')
    return dict(zip(names,allocate_ports(spec,used=used,count=len(names)),strict=True))


def port_policy_services(values,spec):
    rows=require_unique_service_ports(values);allowed=set(parse_port_spec(spec,maximum=65535))
    if not set(rows.values())<=allowed: raise ValueError('Port outside policy')
    return rows


def port_service_changes(before,after):
    a,b=map(port_service_mapping,(before,after))
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':{k:(a[k],b[k]) for k in a if k in b and a[k]!=b[k]}}


def port_service_defaults(values,defaults,*,allowed=None):
    if not isinstance(values,dict) or not isinstance(defaults,dict) or not values.keys()<=defaults.keys(): raise ValueError('Invalid overrides')
    rows=require_unique_service_ports({**defaults,**values})
    return rows if allowed is None else port_policy_services(rows,allowed)

def port_spec_count(spec):
    return len(parse_port_spec(spec,maximum=65535))

def port_spec_disjoint(left,right):
    return not port_intersection(left,right)

def port_spec_symmetric_difference(left,right):
    a,b=(set(parse_port_spec(v,maximum=65535)) for v in (left,right))
    return tuple(sorted(a^b))

def port_service_reverse(values):
    rows=require_unique_service_ports(values)
    return {port:name for name,port in rows.items()}

def port_service_unassigned(names,values):
    if not isinstance(names,(tuple,list)) or len(names)>1000 or any(not isinstance(n,str) or not n for n in names): raise ValueError('Invalid services')
    rows=port_service_mapping(values)
    return tuple(n for n in dict.fromkeys(names) if n not in rows)

def port_service_outside_policy(values,spec):
    allowed=set(parse_port_spec(spec,maximum=65535))
    return {k:v for k,v in port_service_mapping(values).items() if v not in allowed}

def port_free_inventory(spec,*,used=()):
    from itertools import islice
    rows=tuple(islice(used,65536))
    if len(rows)>65535: raise ValueError('Used port budget exceeded')
    occupied=set(map(parse_port,rows))
    return tuple(p for p in parse_port_spec(spec,maximum=65535) if p not in occupied)

def port_contiguous_allocation(spec,*,used=(),count=1):
    if type(count) is not int or not 1<=count<=1024: raise ValueError('Invalid allocation count')
    run=[]
    for p in port_free_inventory(spec,used=used):
        if run and p!=run[-1]+1: run=[]
        run.append(p)
        if len(run)==count: return tuple(run)
    raise ValueError('Insufficient contiguous ports')

def port_fill_services(names,values,spec):
    rows=port_policy_services(values,spec); missing=port_service_unassigned(names,rows)
    return {**rows,**(port_assign_services(missing,spec,used=rows.values()) if missing else {})}

def port_binding_report(values,spec):
    rows=port_service_mapping(values);outside=port_service_outside_policy(rows,spec);collisions=port_service_conflicts(rows)
    return {'bindings':rows,'outside':outside,'collisions':collisions,'valid':not outside and not collisions}
