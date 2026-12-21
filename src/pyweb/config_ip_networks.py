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
