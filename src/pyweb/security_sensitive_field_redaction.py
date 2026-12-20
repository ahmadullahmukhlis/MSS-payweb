from collections.abc import Mapping
from itertools import islice

def redact(value,*,fields=("password","password_hash","authorization","token","secret","cookie"),max_depth=12,max_nodes=10000):
    if type(max_depth) is not int or not 1<=max_depth<=32 or type(max_nodes) is not int or not 1<=max_nodes<=100000 or isinstance(fields,(str,bytes)):raise ValueError("Invalid redaction policy")
    raw=tuple(islice(fields,257))
    if len(raw)>256 or any(not isinstance(name,str) or not 1<=len(name)<=256 for name in raw):raise ValueError("Invalid redaction fields")
    names=frozenset(name.casefold() for name in raw)
    remaining=max_nodes
    def charge():
        nonlocal remaining
        if remaining<=0:raise ValueError("Redaction node budget exceeded")
        remaining-=1
    def walk(node,depth):
        charge()
        if depth>=max_depth:return "[TRUNCATED]"
        if isinstance(node,Mapping):
            result={}
            for key,item in node.items():
                if not isinstance(key,(str,int,float,bool)) and key is not None:raise ValueError("Unsupported mapping key")
                name=str(key)
                if name in result:raise ValueError("Ambiguous mapping key")
                if name.casefold() in names:
                    charge()
                    result[name]="[REDACTED]"
                else:result[name]=walk(item,depth+1)
            return result
        if isinstance(node,(list,tuple)):return [walk(item,depth+1) for item in node]
        if node is None or isinstance(node,(str,int,float,bool)):return node
        return "[UNSUPPORTED]"
    return walk(value,0)
