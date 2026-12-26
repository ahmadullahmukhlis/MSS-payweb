"""Bounded CIDR partition plans for network configuration."""
from ipaddress import ip_network,ip_address
from itertools import islice

class CIDRPartition:
    def __init__(self, network, prefix):
        self._network=ip_network(network,strict=True)
        if type(prefix) is not int or not self._network.prefixlen<=prefix<=self._network.max_prefixlen:
            raise ValueError("Invalid partition prefix")
        self._prefix=prefix
        self._count=1<<(prefix-self._network.prefixlen)
        self._width=1<<(self._network.max_prefixlen-prefix)
    def count(self): return self._count
    def addresses_per_subnet(self): return self._width
    def subnet(self,index):
        if type(index) is not int or not 0<=index<self._count: raise IndexError(index)
        address=self._network.network_address+index*self._width
        return ip_network((address,self._prefix))
    def contains(self,address):
        return ip_address(address) in self._network
    def index(self,address):
        value=ip_address(address)
        if value not in self._network: raise ValueError("Address outside partition")
        return (int(value)-int(self._network.network_address))//self._width
    def locate(self,address): return self.subnet(self.index(address))
    def page(self,offset,size):
        if type(offset) is not int or type(size) is not int or not 0<=offset<=self._count or not 0<=size<=10000:
            raise ValueError("Invalid partition page")
        return tuple(self.subnet(i) for i in range(offset,min(offset+size,self._count)))
    def first(self): return self.subnet(0)
    def last(self): return self.subnet(self._count-1)
    def group_addresses(self,addresses):
        rows=tuple(islice(addresses,100001))
        if len(rows)>100000: raise ValueError("Address budget exceeded")
        result={}
        for address in rows:
            value=ip_address(address)
            result.setdefault(self.locate(value),[]).append(value)
        return {key:tuple(values) for key,values in result.items()}
