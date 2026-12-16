from dataclasses import dataclass
import re
from collections.abc import Mapping
from copy import deepcopy

@dataclass(frozen=True)
class BatchOperation:
    operation_id:str
    action:str
    data:dict

def validate_batch(operations, allowed_actions, *, maximum=50):
    if not isinstance(operations,(list,tuple)) or type(maximum) is not int or not 1<=maximum<=1000 or len(operations)>maximum:
        raise ValueError("Invalid batch size")
    result=[]
    seen=set()
    for row in operations:
        if not isinstance(row,Mapping) or set(row)!={"id","action","data"}:
            raise ValueError("Invalid operation shape")
        key,action,data=row["id"],row["action"],row["data"]
        if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",key) or key in seen:
            raise ValueError("Invalid operation identifier")
        if not isinstance(action,str) or action not in allowed_actions or not isinstance(data,dict):
            raise ValueError("Invalid operation")
        seen.add(key)
        result.append(BatchOperation(key,action,deepcopy(data)))
    return tuple(result)
