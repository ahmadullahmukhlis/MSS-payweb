from collections.abc import Mapping

def required_keys(values, keys, *, reject_blank=True):
    if not isinstance(values,Mapping) or isinstance(keys,(str,bytes)):
        raise TypeError("Expected mapping and key collection")
    from itertools import islice
    if type(reject_blank) is not bool:raise ValueError('Invalid blank policy')
    keys=tuple(islice(keys,1001))
    if len(keys)>1000:raise ValueError('Too many configuration keys')
    if any(not isinstance(k,str) or not k for k in keys):
        raise ValueError("Invalid configuration key")
    missing=tuple(dict.fromkeys(k for k in keys if k not in values or values[k] is None or (reject_blank and isinstance(values[k],str) and not values[k].strip())))
    if missing:
        raise ValueError("Missing configuration keys: "+", ".join(missing))
    return {k:values[k] for k in keys}
