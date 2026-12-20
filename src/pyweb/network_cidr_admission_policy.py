"""Pure IP-literal authorization policy; no DNS or proxy-header trust."""
from itertools import islice
from .network_addresses import parse_address, parse_network

class NetworkAdmission:
    def __init__(self, *, allow, deny=(), maximum=256, mapped_ipv4=False):
        if type(maximum) is not int or not 1 <= maximum <= 4096 or type(mapped_ipv4) is not bool:
            raise ValueError("Invalid network policy")
        self.allow = self._parse(allow, maximum)
        self.deny = self._parse(deny, maximum)
        if len(self.allow) + len(self.deny) > maximum:
            raise ValueError("Too many network rules")
        self.mapped_ipv4 = mapped_ipv4

    @staticmethod
    def _parse(values, maximum):
        items = list(islice(values, maximum+1))
        if len(items)>maximum:
            raise ValueError("Too many network rules")
        if any(not isinstance(v,str) or len(v)>128 or "%" in v or "/" not in v for v in items):
            raise ValueError("Expected CIDR literals")
        networks = tuple(parse_network(v) for v in items)
        if len(set(networks)) != len(networks):
            raise ValueError("Duplicate network")
        return networks

    def permits(self, value):
        if not isinstance(value,str) or len(value)>128 or "%" in value:
            return False
        try:
            addr = parse_address(value)
        except ValueError:
            return False
        if self.mapped_ipv4 and addr.version == 6 and addr.ipv4_mapped is not None:
            addr = addr.ipv4_mapped
        if any(addr.version == n.version and addr in n for n in self.deny):
            return False
        return any(addr.version == n.version and addr in n for n in self.allow)
