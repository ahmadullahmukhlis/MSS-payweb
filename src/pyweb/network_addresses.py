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

def prefix_length(network):
    return parse_network(network).prefixlen

def address_count(network):
    return parse_network(network).num_addresses

def is_subnet(child, parent):
    a, b = parse_network(child), parse_network(parent)
    return a.version == b.version and a.subnet_of(b)

def common_supernet(left, right):
    a, b = parse_network(left), parse_network(right)
    if a.version != b.version:
        raise ValueError("Mixed address families")
    lo, hi = min(int(a.network_address), int(b.network_address)), max(int(a.broadcast_address), int(b.broadcast_address))
    prefix = a.max_prefixlen - (lo ^ hi).bit_length()
    return str(type(a)((lo, prefix), strict=False))

def split_network(network, prefix, *, maximum=1024):
    n = parse_network(network)
    if type(prefix) is not int or not n.prefixlen <= prefix <= n.max_prefixlen:
        raise ValueError("Invalid split prefix")
    if type(maximum) is not int or not 1 <= maximum <= 10000 or 2 ** (prefix - n.prefixlen) > maximum:
        raise ValueError("Subnet budget exceeded")
    return tuple(str(x) for x in n.subnets(new_prefix=prefix))

def exclude_network(network, excluded):
    a, b = parse_network(network), parse_network(excluded)
    if a.version != b.version or not b.subnet_of(a):
        raise ValueError("Exclusion is not a subnet")
    return tuple(str(x) for x in a.address_exclude(b))

def range_to_networks(first, last):
    a, b = parse_address(first), parse_address(last)
    if a.version != b.version or int(a) > int(b):
        raise ValueError("Invalid address range")
    return tuple(str(n) for n in ipaddress.summarize_address_range(a,b))

def address_at(network, index):
    n = parse_network(network)
    if type(index) is not int or not 0 <= index < n.num_addresses:
        raise ValueError("Address outside network")
    return str(n[index])

def address_offset(network, address):
    n, a = parse_network(network), parse_address(address)
    if a not in n:
        raise ValueError("Address outside network")
    return int(a) - int(n.network_address)

def mapped_ipv4(address):
    a = parse_address(address)
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped is not None:
        return str(a.ipv4_mapped)
    return str(a) if isinstance(a, ipaddress.IPv4Address) else None

def address_family(value):
    return "ipv4" if parse_address(value).version==4 else "ipv6"

def address_flags(value):
    a=parse_address(value)
    return {k:getattr(a,"is_"+k) for k in ("private","global","loopback","link_local","multicast","unspecified","reserved")}

def host_network(value):
    a=parse_address(value)
    return f"{a}/{a.max_prefixlen}"

def network_intersection(left,right):
    a,b=parse_network(left),parse_network(right)
    if a.version!=b.version or not a.overlaps(b): return None
    return str(a if a.subnet_of(b) else b)

def network_contains_range(network,first,last):
    n,a,b=parse_network(network),parse_address(first),parse_address(last)
    if a.version!=b.version or int(a)>int(b): raise ValueError("Invalid range")
    return a in n and b in n

def address_distance(first,last):
    a,b=parse_address(first),parse_address(last)
    if a.version!=b.version: raise ValueError("Mixed families")
    return int(b)-int(a)

def address_shift(value,offset):
    a=parse_address(value)
    if type(offset) is not int: raise TypeError("Expected offset")
    return str(a+offset)

def network_coverage(networks):
    return sum(parse_network(n).num_addresses for n in collapse_networks(networks))

def longest_prefix_match(value,networks):
    matches=matching_networks(value,networks)
    return max(matches,key=prefix_length,default=None)

def address_policy(value,allowed,denied=()):
    a=parse_address(value)
    allow=tuple(map(parse_network,allowed)); deny=tuple(map(parse_network,denied))
    return any(a in n for n in allow) and not any(a in n for n in deny)

def address_integer(value):
    return int(parse_address(value))

def integer_address(value,version):
    if type(value) is not int or type(version) is not int or version not in (4,6) or not 0<=value<2**(32 if version==4 else 128): raise ValueError('Invalid address integer')
    return str((ipaddress.IPv4Address if version==4 else ipaddress.IPv6Address)(value))

def network_mask(network):
    return str(parse_network(network).netmask)

def network_hostmask(network):
    return str(parse_network(network).hostmask)

def network_supernet(network,prefix):
    n=parse_network(network)
    if type(prefix) is not int or not 0<=prefix<=n.prefixlen: raise ValueError('Invalid prefix')
    return str(n.supernet(new_prefix=prefix))

def matching_networks(value,networks):
    from itertools import islice
    a=parse_address(value); rows=tuple(islice(networks,1001))
    if len(rows)>1000: raise ValueError('Network budget exceeded')
    return tuple(str(n) for n in map(parse_network,rows) if a in n)

def network_host_count(network):
    n=parse_network(network)
    if n.prefixlen>=n.max_prefixlen-1: return n.num_addresses
    return n.num_addresses-(2 if n.version==4 else 1)

def address_policy_report(value):
    a=parse_address(value)
    return {'version':a.version,'loopback':a.is_loopback,'link_local':a.is_link_local,'multicast':a.is_multicast,'unspecified':a.is_unspecified,'global':a.is_global}
