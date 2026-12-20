from collections.abc import Mapping

def exclusive_fields(data, fields, *, required=False):
    if not isinstance(data,Mapping) or isinstance(fields,str):
        raise TypeError("Expected mapping and field collection")
    fields=tuple(fields)
    if not fields or any(not isinstance(f,str) or not f for f in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid fields")
    count=sum(f in data and data[f] is not None for f in fields)
    return count==1 if required else count<=1
