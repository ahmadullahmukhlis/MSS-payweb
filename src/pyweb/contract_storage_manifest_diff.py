def _validate(inventory):
    if not isinstance(inventory,dict) or len(inventory)>10000:
        raise ValueError("Invalid inventory")
    for name,size in inventory.items():
        if not isinstance(name,str) or not name or type(size) is not int or not 0<=size<2**63:
            raise ValueError("Invalid object size")
    return inventory

def inventory_bytes(inventory):
    return sum(_validate(inventory).values())

def inventory_growth(before,after):
    return inventory_bytes(after)-inventory_bytes(before)

def growing_objects(before,after):
    a,b=_validate(before),_validate(after)
    return tuple(sorted(k for k in a.keys()&b.keys() if b[k]>a[k]))

def shrinking_objects(before,after):
    return growing_objects(after,before)

def largest_objects(inventory,count):
    if type(count) is not int or count<0:
        raise ValueError("Invalid limit")
    return tuple(sorted(_validate(inventory).items(),key=lambda item:(-item[1],item[0]))[:count])
