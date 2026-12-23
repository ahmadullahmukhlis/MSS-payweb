from ipaddress import ip_address, ip_network

def _port(port):
    if type(port) is not int or not 1<=port<=65535: raise ValueError('Invalid port')
    return port

def endpoint_format(host,port):
    a=ip_address(host)
    return f'[{a}]:{_port(port)}' if a.version==6 else f'{a}:{_port(port)}'


def endpoint_parse(value):
    if value.startswith('['):
        host,sep,port=value[1:].partition(']:')
        if not sep or ip_address(host).version!=6: raise ValueError('Invalid IPv6 endpoint')
    else:
        host,sep,port=value.partition(':')
        if not sep or ip_address(host).version!=4: raise ValueError('Invalid IPv4 endpoint')
    if not port.isascii() or not port.isdecimal() or len(port)>5: raise ValueError('Invalid port')
    return str(ip_address(host)),_port(int(port))


def endpoint_normalize(value):
    return endpoint_format(*endpoint_parse(value))


def endpoint_version(value):
    return ip_address(endpoint_parse(value)[0]).version


def endpoint_loopback(value):
    return ip_address(endpoint_parse(value)[0]).is_loopback


def endpoint_in_network(value,network):
    return ip_address(endpoint_parse(value)[0]) in ip_network(network)


def endpoint_port_allowed(value,ports):
    return endpoint_parse(value)[1] in ports


def endpoint_same_host(a,b):
    return endpoint_parse(a)[0]==endpoint_parse(b)[0]


def endpoint_replace_port(value,port):
    return endpoint_format(endpoint_parse(value)[0],port)


def endpoint_require_networks(value,networks):
    if not any(endpoint_in_network(value,n) for n in networks): raise ValueError('Endpoint outside permitted networks')
    return endpoint_normalize(value)

def strict_endpoint(value):
    if not isinstance(value,str) or not 1<=len(value)<=128 or '%' in value:raise ValueError('Invalid IP endpoint')
    host,port=endpoint_parse(value)
    if endpoint_format(host,port)!=value:raise ValueError('Noncanonical IP endpoint')
    return host,port

def endpoint_port_ranges(ranges):
    if not isinstance(ranges,(tuple,list)) or not 1<=len(ranges)<=100:raise ValueError('Invalid port ranges')
    rows=[]
    for row in ranges:
        if not isinstance(row,(tuple,list)) or len(row)!=2:raise ValueError('Invalid range')
        a,b=map(_port,row)
        if a>b:raise ValueError('Reversed range')
        rows.append((a,b))
    result=[]
    for a,b in sorted(rows):
        if result and a<=result[-1][1]+1:result[-1]=(result[-1][0],max(b,result[-1][1]))
        else:result.append((a,b))
    return tuple(result)

def endpoint_networks(networks):
    if not isinstance(networks,(tuple,list)) or not 1<=len(networks)<=100 or any(not isinstance(v,str) or len(v)>80 or '%' in v for v in networks):raise ValueError('Invalid networks')
    return tuple(dict.fromkeys(ip_network(v,strict=True) for v in networks))

def endpoint_address_kind(value):
    host,_=strict_endpoint(value);a=ip_address(host)
    if a.version==6 and a.ipv4_mapped is not None:a=a.ipv4_mapped
    if a.is_unspecified:return 'unspecified'
    if a.is_loopback:return 'loopback'
    if a.is_link_local:return 'link-local'
    if a.is_multicast:return 'multicast'
    if a.is_reserved:return 'reserved'
    if a.is_private:return 'private'
    return 'global' if a.is_global else 'other'

def endpoint_policy(*,networks,ports,deny_kinds=('unspecified','multicast','link-local','loopback','reserved','other')):
    endpoint_networks(networks);endpoint_port_ranges(ports)
    if not isinstance(deny_kinds,(list,tuple)) or any(k not in ('unspecified','multicast','link-local','loopback','reserved','other','private','global') for k in deny_kinds):raise ValueError('Invalid deny policy')
    return {'networks':tuple(str(v) for v in endpoint_networks(networks)),'ports':endpoint_port_ranges(ports),'deny_kinds':tuple(dict.fromkeys(deny_kinds))}

def endpoint_policy_decision(value,policy):
    p=endpoint_policy(**policy);host,port=strict_endpoint(value);a=ip_address(host)
    if a.version==6 and a.ipv4_mapped is not None:a=a.ipv4_mapped
    if endpoint_address_kind(value) in p['deny_kinds']:return 'address-kind'
    if not any(a in n for n in endpoint_networks(p['networks'])):return 'network'
    if not any(lo<=port<=hi for lo,hi in p['ports']):return 'port'
    return 'allowed'

def endpoint_require_policy(value,policy):
    if endpoint_policy_decision(value,policy)!='allowed':raise PermissionError('Endpoint denied')
    return strict_endpoint(value)

def endpoint_policy_batch(values,policy):
    if not isinstance(values,(list,tuple)) or not 1<=len(values)<=1000 or any(not isinstance(v,str) for v in values) or len(set(values))!=len(values):raise ValueError('Invalid endpoint inventory')
    return {v:endpoint_policy_decision(v,policy) for v in values}

def endpoint_require_batch(values,policy):
    decisions=endpoint_policy_batch(values,policy)
    if any(v!='allowed' for v in decisions.values()):raise PermissionError('Endpoint selection denied')
    return tuple(strict_endpoint(v) for v in values)

def endpoint_sockaddr(value,policy):
    host,port=endpoint_require_policy(value,policy);a=ip_address(host)
    return (host,port,0,0) if a.version==6 else (host,port)
