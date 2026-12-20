from collections.abc import Mapping
def group_related(rows, parent_keys, *, foreign_key, maximum=100000):
    if not isinstance(foreign_key,str) or not foreign_key or type(maximum) is not int or maximum<1: raise ValueError("Invalid loader options")
    groups={key:[] for key in parent_keys}
    for i,row in enumerate(rows):
        if i>=maximum: raise ValueError("Row limit exceeded")
        if not isinstance(row,Mapping) or foreign_key not in row: raise ValueError("Missing relationship key")
        key=row[foreign_key]
        if key in groups: groups[key].append(dict(row))
    return {key:tuple(items) for key,items in groups.items()}
