"""Classify create/update/delete/unchanged records without modifying inputs."""
from collections.abc import Mapping
from itertools import islice
from .collection_analysis import index_by

def keyed_changes(before, after, *, identity, fields, maximum=1000):
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("Invalid record limit")
    if not isinstance(identity,str) or not identity:
        raise ValueError("Invalid identity field")
    fields=tuple(islice(fields,101))
    if not fields or len(fields)>100 or any(not isinstance(f,str) or not f or f==identity for f in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid comparison fields")
    def inventory(source):
        rows=list(islice(source,maximum+1))
        if len(rows)>maximum:
            raise ValueError("Record limit exceeded")
        for row in rows:
            if not isinstance(row,Mapping) or type(row.get(identity)) not in (str,int) or row[identity]=="" or any(f not in row for f in fields):
                raise ValueError("Invalid comparison record")
        return index_by(rows,lambda r:r[identity])
    left,right=inventory(before),inventory(after)
    result={"created":[],"deleted":[],"updated":[],"unchanged":[]}
    for key in left:
        if key not in right:
            result["deleted"].append(key)
            continue
        changed=tuple(f for f in fields if left[key][f]!=right[key][f])
        if changed:
            result["updated"].append({"identity":key,"fields":changed})
        else:
            result["unchanged"].append(key)
    result["created"]=[key for key in right if key not in left]
    return result
