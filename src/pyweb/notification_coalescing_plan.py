from collections.abc import Mapping

def coalesce_notifications(records, *, key_fields=("recipient","topic"), maximum=10000):
    if isinstance(key_fields,str) or type(maximum) is not int or not 1<=maximum<=100000:
        raise ValueError("Invalid coalescing configuration")
    fields=tuple(key_fields)
    if not fields or any(not isinstance(f,str) or not f for f in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid key fields")
    groups={}
    for index,record in enumerate(records):
        if index>=maximum: raise ValueError("Record limit exceeded")
        if not isinstance(record,Mapping) or any(f not in record or not isinstance(record[f],str) or not record[f] for f in fields):
            raise ValueError("Missing or invalid grouping key")
        key=tuple(record[f] for f in fields)
        groups.setdefault(key,[]).append(index)
    return tuple((key,tuple(indices)) for key,indices in groups.items())
