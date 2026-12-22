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
