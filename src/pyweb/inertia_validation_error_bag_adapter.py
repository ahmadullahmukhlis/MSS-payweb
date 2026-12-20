from .inertia import key
def error_bag(errors,*,name=None,max_fields=100):
    if not isinstance(errors,dict) or type(max_fields) is not int or not 1<=max_fields<=1000 or len(errors)>max_fields:raise ValueError("Invalid errors")
    result={}
    for field,message in errors.items():
        if not isinstance(field,str) or not field or len(field)>200 or any(part in ("__proto__","constructor","prototype") for part in field.split(".")):raise ValueError("Invalid field")
        if not isinstance(message,str) or len(message)>1000:raise ValueError("Invalid message")
        result[field]=message
    if name is None:return result
    if not key(name):raise ValueError("Invalid bag")
    return {name:result}

def validate_bags(bags,*,max_total=100):
    if type(max_total) is not int or not 1<=max_total<=1000 or not isinstance(bags,dict) or len(bags)>32:raise ValueError("Invalid bags")
    result={};total=0
    for name,fields in bags.items():
        result.update(error_bag(fields,name=name,max_fields=max_total))
        total+=len(fields)
        if total>max_total:raise ValueError("Error bag budget exceeded")
    return result

def merge_bags(*bags, max_total=100):
    merged={}
    for group in bags:
        for name,fields in validate_bags(group,max_total=max_total).items():
            current=merged.setdefault(name,{})
            if current.keys()&fields.keys():raise ValueError("Duplicate error field")
            current.update(fields)
    return validate_bags(merged,max_total=max_total)

def select_bag(bags,name):
    if not key(name):raise ValueError("Invalid bag")
    return validate_bags(bags).get(name,{})

def select_fields(errors,fields):
    errors=error_bag(errors)
    if not isinstance(fields,(tuple,list)) or len(fields)>100 or any(not isinstance(n,str) for n in fields):raise ValueError("Invalid fields")
    return {name:errors[name] for name in dict.fromkeys(fields) if name in errors}

def field_names(errors):
    return tuple(sorted(error_bag(errors)))

def error_count(bags):
    return sum(len(fields) for fields in validate_bags(bags).values())

def nonempty_bags(bags):
    return tuple(name for name,fields in validate_bags(bags).items() if fields)

def without_fields(errors,fields):
    errors=error_bag(errors)
    if not isinstance(fields,(tuple,list)) or any(not isinstance(n,str) for n in fields):raise ValueError("Invalid fields")
    return {name:value for name,value in errors.items() if name not in fields}

def bag_report(bags):
    bags=validate_bags(bags)
    return {"counts":{name:len(fields) for name,fields in bags.items()},"total":error_count(bags),"nonempty":nonempty_bags(bags)}

def bag_json(bags,*,max_bytes=65536):
    import json
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid byte budget")
    raw=json.dumps(validate_bags(bags),ensure_ascii=False,separators=(",",":"))
    if len(raw.encode("utf-8"))>max_bytes:raise ValueError("Error bags exceed budget")
    return raw
