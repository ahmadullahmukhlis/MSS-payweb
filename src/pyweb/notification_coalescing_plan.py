from collections.abc import Mapping

def coalesce_notifications(records, *, key_fields=("recipient","topic"), maximum=10000):
    if isinstance(key_fields,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=100000:
        raise ValueError("Invalid coalescing configuration")
    from itertools import islice
    fields=tuple(islice(key_fields,33))
    if len(fields)>32:raise ValueError('Too many grouping fields')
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


def coalesced_records(records,*,key_fields=("recipient","topic"),maximum=10000,keep="last"):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=100000 or keep not in ("first","last"):raise ValueError("Invalid delivery plan")
    rows=tuple(islice(records,maximum+1))
    groups=coalesce_notifications(rows,key_fields=key_fields,maximum=maximum)
    return tuple({"key":key,"count":len(indices),"record":dict(rows[indices[0 if keep=="first" else -1]])} for key,indices in groups)
