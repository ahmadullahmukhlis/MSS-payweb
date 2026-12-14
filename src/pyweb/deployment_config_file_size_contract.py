import json
from pathlib import Path
def load_config(path,*,max_bytes=262144,required=()):
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216:raise ValueError("Invalid byte budget")
    with Path(path).open("rb") as stream:raw=stream.read(max_bytes+1)
    if len(raw)>max_bytes:raise ValueError("Configuration exceeds budget")
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError("Duplicate configuration key")
            result[k]=v
        return result
    def reject(value):raise ValueError("Nonfinite configuration value")
    data=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=reject)
    if not isinstance(data,dict) or any(key not in data for key in required):raise ValueError("Invalid configuration contract")
    return data
