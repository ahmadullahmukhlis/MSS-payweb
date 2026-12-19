from fastapi import Request,HTTPException
from itertools import islice
def _names(values):
    if isinstance(values,(str,bytes)):raise ValueError("Expected parameter names")
    names=tuple(islice(values,257))
    if len(names)>256 or any(not isinstance(n,str) or not 1<=len(n)<=128 or any(ord(c)<32 or ord(c)==127 for c in n) for n in names):raise ValueError("Invalid parameter names")
    return frozenset(names)
def query_policy(*,allowed,repeatable=(),required=(),max_items=256,max_value_length=4096):
    allowed,repeatable,required=map(_names,(allowed,repeatable,required))
    if not repeatable<=allowed or not required<=allowed or type(max_items) is not int or not 1<=max_items<=1024 or type(max_value_length) is not int or not 0<=max_value_length<=65536:raise ValueError("Invalid query policy")
    async def validate(request:Request):
        seen=set()
        for i,(key,value) in enumerate(request.query_params.multi_items(),1):
            if i>max_items or len(value)>max_value_length or key not in allowed or (key in seen and key not in repeatable):raise HTTPException(400,"Unexpected query parameter")
            seen.add(key)
        if not required<=seen:raise HTTPException(400,"Missing query parameter")
        return request.query_params
    return validate
