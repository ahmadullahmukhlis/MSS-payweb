import ipaddress
def parse_address(value):return ipaddress.ip_address(value)
def parse_network(value):return ipaddress.ip_network(value,strict=True)
def normalize_address(value):return str(parse_address(value))
def normalize_network(value):return str(ipaddress.ip_network(value,strict=False))
def address_version(value):return parse_address(value).version
def in_network(value,network):return parse_address(value) in parse_network(network)
def in_any_network(value,networks):return any(in_network(value,n) for n in networks)
def is_loopback(value):return parse_address(value).is_loopback
def is_global(value):return parse_address(value).is_global
def overlaps(left,right):return parse_network(left).overlaps(parse_network(right))
def network_bounds(network):
    n=parse_network(network)
    return str(n.network_address),str(n.broadcast_address)
def collapse_networks(networks):
    parsed=[parse_network(n) for n in networks]
    return [str(n) for version in (4,6) for n in ipaddress.collapse_addresses(x for x in parsed if x.version==version)]
