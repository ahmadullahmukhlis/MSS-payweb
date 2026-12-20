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
