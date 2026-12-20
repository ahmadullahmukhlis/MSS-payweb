from .inertia import lazy
def bounded_prop(loader,*,max_items=1000):
    if not callable(loader) or type(max_items) is not int or not 1<=max_items<=100000:raise ValueError("Invalid prop loader")
    def load():
        rows=[]
        for item in loader():
            if len(rows)>=max_items:raise ValueError("Prop item budget exceeded")
            rows.append(item)
        return rows
    return lazy(load)

def validate_budget(max_items):
    if type(max_items) is not int or not 1<=max_items<=100000:
        raise ValueError("Invalid item budget")
    return max_items

def collect_items(loader,*,max_items=1000):
    if not callable(loader):
        raise TypeError("Loader required")
    validate_budget(max_items)
    from itertools import islice
    rows=list(islice(loader(),max_items+1))
    if len(rows)>max_items:
        raise ValueError("Item budget exceeded")
    return rows

def mapped_prop(loader,transform,*,max_items=1000):
    validate_budget(max_items)
    if not callable(loader) or not callable(transform):
        raise TypeError("Callbacks required")
    return lazy(lambda:[transform(row) for row in collect_items(loader,max_items=max_items)])

def filtered_prop(loader,predicate,*,max_items=1000):
    validate_budget(max_items)
    if not callable(loader) or not callable(predicate):
        raise TypeError("Callbacks required")
    return lazy(lambda:[row for row in collect_items(loader,max_items=max_items) if predicate(row)])

def unique_prop(loader,identity,*,max_items=1000):
    validate_budget(max_items)
    if not callable(loader) or not callable(identity):
        raise TypeError("Callbacks required")
    def load():
        result=[];seen=set()
        for row in collect_items(loader,max_items=max_items):
            k=identity(row)
            if k not in seen:
                seen.add(k);result.append(row)
        return result
    return lazy(load)

def window_prop(loader,*,offset=0,limit=100,max_items=1000):
    validate_budget(max_items)
    if type(offset) is not int or type(limit) is not int or offset<0 or limit<1 or offset+limit>max_items or not callable(loader):
        raise ValueError("Invalid item window")
    return lazy(lambda:collect_items(loader,max_items=max_items)[offset:offset+limit])

def counted_prop(loader,*,max_items=1000):
    validate_budget(max_items)
    if not callable(loader):
        raise TypeError("Loader required")
    def load():
        rows=collect_items(loader,max_items=max_items)
        return {"items":rows,"count":len(rows)}
    return lazy(load)

def required_prop(loader,*,min_items=1,max_items=1000):
    validate_budget(max_items)
    if type(min_items) is not int or not 0<=min_items<=max_items or not callable(loader):
        raise ValueError("Invalid item requirement")
    def load():
        rows=collect_items(loader,max_items=max_items)
        if len(rows)<min_items:
            raise ValueError("Too few items")
        return rows
    return lazy(load)

def json_budget_prop(loader,*,max_items=1000,max_bytes=65536):
    import json
    validate_budget(max_items)
    if type(max_bytes) is not int or not 1<=max_bytes<=16777216 or not callable(loader):
        raise ValueError("Invalid byte budget")
    def load():
        rows=collect_items(loader,max_items=max_items)
        if len(json.dumps(rows,allow_nan=False,separators=(",",":"),ensure_ascii=False).encode())>max_bytes:
            raise ValueError("Prop byte budget exceeded")
        return rows
    return lazy(load)

def grouped_prop(loader,identity,*,max_items=1000):
    validate_budget(max_items)
    if not callable(loader) or not callable(identity):
        raise TypeError("Callbacks required")
    def load():
        result={}
        for row in collect_items(loader,max_items=max_items):
            k=identity(row)
            if not isinstance(k,str) or not k or k in ("__proto__","constructor","prototype"):
                raise ValueError("Invalid group")
            result.setdefault(k,[]).append(row)
        return result
    return lazy(load)
