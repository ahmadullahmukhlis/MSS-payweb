from ipaddress import ip_network, ip_address

def parse_networks(values):
    if isinstance(values,(str,bytes)): raise TypeError("Expected collection")
    from itertools import islice
    values=tuple(islice(values,1025))
    if len(values)>1024:raise ValueError('Too many networks')
    result=[]
    for value in values:
        if not isinstance(value,str) or len(value)>128: raise ValueError("Invalid network")
        network=ip_network(value,strict=True)
        if network not in result: result.append(network)
    return tuple(result)

def address_in_networks(address,networks):
    ip=ip_address(address)
    return any(ip.version==network.version and ip in network for network in networks)


def network_strings(values):
    return tuple(str(v) for v in parse_networks(values))


def collapse_networks(values):
    from ipaddress import collapse_addresses
    rows=parse_networks(values)
    return tuple(str(n) for version in (4,6) for n in collapse_addresses(n for n in rows if n.version==version))


def network_overlaps(left,right):
    a,b=parse_networks([left,right]) if left!=right else (ip_network(left,strict=True),ip_network(right,strict=True))
    return a.version==b.version and a.overlaps(b)


def require_address(address,values):
    ip=ip_address(address)
    if not address_in_networks(ip,parse_networks(values)): raise PermissionError('Address not allowed')
    return str(ip)


def network_contains(parent,child):
    a,b=ip_network(parent,strict=True),ip_network(child,strict=True)
    return a.version==b.version and b.subnet_of(a)


def network_intersections(left,right):
    a,b=map(parse_networks,(left,right));rows=set()
    for x in a:
        for y in b:
            if x.version==y.version and x.overlaps(y): rows.add(x if x.prefixlen>=y.prefixlen else y)
    return collapse_networks([str(n) for n in rows])


def network_exclude(values,excluded,*,maximum=1024):
    if type(maximum) is not int or not 1<=maximum<=1024: raise ValueError('Invalid network budget')
    rows=list(parse_networks(values))
    for deny in parse_networks(excluded):
        result=[]
        for net in rows:
            if net.version!=deny.version or not net.overlaps(deny): result.append(net)
            elif deny.subnet_of(net): result.extend(net.address_exclude(deny))
            if len(result)>maximum: raise ValueError('Network expansion exceeded')
        rows=result
    return collapse_networks([str(n) for n in rows])


def address_policy(address,*,allowed,denied=()):
    ip=ip_address(address);allow,deny=map(parse_networks,(allowed,denied))
    return address_in_networks(ip,allow) and not address_in_networks(ip,deny)


def network_address_count(values):
    return sum(n.num_addresses for n in parse_networks(collapse_networks(values)))


def network_fields(values,fields):
    if not isinstance(values,dict) or not isinstance(fields,(tuple,list)) or len(fields)>1000: raise ValueError('Invalid network fields')
    return {k:network_strings(values[k]) for k in fields}


def network_version_groups(values):
    rows=parse_networks(values)
    return {v:tuple(str(n) for n in rows if n.version==v) for v in (4,6)}


def network_match(address,values):
    ip=ip_address(address);rows=[n for n in parse_networks(values) if n.version==ip.version and ip in n]
    return str(max(rows,key=lambda n:n.prefixlen)) if rows else None


def network_require_match(address,values):
    row=network_match(address,values)
    if row is None: raise PermissionError('Address denied')
    return row


def network_batch_addresses(addresses,values,*,maximum=1000):
    from itertools import islice
    if isinstance(addresses,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid address budget')
    rows=tuple(islice(addresses,maximum+1));nets=parse_networks(values)
    if len(rows)>maximum: raise ValueError('Address budget exceeded')
    return tuple(address_in_networks(v,nets) for v in rows)


def network_policy_report(address,*,allowed,denied=()):
    a,b=network_match(address,allowed),network_match(address,denied)
    return {'allowed':a is not None and b is None,'allow_match':a,'deny_match':b}


def network_is_subset(requested,allowed):
    return not network_exclude(requested,allowed)


def network_restrict(requested,allowed):
    rows=network_strings(requested)
    if not network_is_subset(rows,allowed): raise PermissionError('Network expansion denied')
    return rows


def network_policy_changes(before,after):
    a,b=map(collapse_networks,(before,after))
    return {'added':network_exclude(b,a),'removed':network_exclude(a,b)}


def network_subnets(value,prefix,*,maximum=1024):
    from itertools import islice
    n,=parse_networks([value])
    if type(prefix) is not int or not n.prefixlen<=prefix<=n.max_prefixlen or type(maximum) is not int or not 1<=maximum<=1024 or 2**(prefix-n.prefixlen)>maximum: raise ValueError('Subnet budget exceeded')
    return (str(n),) if prefix==n.prefixlen else tuple(str(v) for v in n.subnets(new_prefix=prefix))


def network_policy_callback(allowed,*,denied=()):
    a,b=network_strings(allowed),network_strings(denied)
    return lambda address:network_policy_report(address,allowed=a,denied=b)['allowed']

def network_effective_allowlist(allowed,denied=(),*,maximum=1024):
    return network_exclude(allowed,denied,maximum=maximum)

def network_policy_document(allowed,denied=()):
    return {'allowed':collapse_networks(allowed),'denied':collapse_networks(denied)}

def network_policy_from_document(document):
    if not isinstance(document,dict) or set(document)!={'allowed','denied'}: raise ValueError('Invalid policy document')
    return network_policy_document(**document)

def network_policy_digest(document):
    import hashlib,json
    return hashlib.sha256(json.dumps(network_policy_from_document(document),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def network_effective_changes(before,after):
    a,b=map(network_policy_from_document,(before,after))
    return network_policy_changes(network_effective_allowlist(**a),network_effective_allowlist(**b))

def network_policy_require_restriction(before,after):
    rows=network_effective_changes(before,after)
    if rows['added']: raise PermissionError('Effective network expanded')
    return network_policy_from_document(after)

def network_policy_address_inventory(addresses,document,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000 or isinstance(addresses,(str,bytes)): raise ValueError('Invalid address inventory')
    rows=tuple(islice(addresses,maximum+1));policy=network_policy_from_document(document)
    if len(rows)>maximum: raise ValueError('Address budget exceeded')
    return tuple((str(ip_address(v)),address_policy(v,**policy)) for v in rows)

def network_policy_require_addresses(addresses,document,**options):
    rows=network_policy_address_inventory(addresses,document,**options)
    if any(not v for _,v in rows): raise PermissionError('Address denied')
    return tuple(k for k,_ in rows)

def network_policy_denial_overlap(document):
    row=network_policy_from_document(document)
    return network_intersections(row['allowed'],row['denied'])

def network_policy_capacity(document):
    row=network_policy_from_document(document);allowed=network_address_count(row['allowed']);effective=network_address_count(network_effective_allowlist(**row))
    return {'allowed':allowed,'effective':effective,'excluded':allowed-effective}
