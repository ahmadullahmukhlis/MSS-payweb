from collections.abc import Mapping

def redact(value,*,fields=("password","password_hash","authorization","token","secret","cookie"),max_depth=12):
    if type(max_depth) is not int or not 1<=max_depth<=32:raise ValueError("Invalid depth")
    names=frozenset(name.casefold() for name in fields)
    def walk(node,depth):
        if depth>=max_depth:return "[TRUNCATED]"
        if isinstance(node,Mapping):
            return {str(key):"[REDACTED]" if str(key).casefold() in names else walk(item,depth+1) for key,item in node.items()}
        if isinstance(node,(list,tuple)):return [walk(item,depth+1) for item in node]
        if node is None or isinstance(node,(str,int,float,bool)):return node
        return "[UNSUPPORTED]"
    return walk(value,0)
