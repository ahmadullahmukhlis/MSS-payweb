from sqlalchemy import inspect
from itertools import islice

def view_inventory(db,names,*,schema=None,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid view policy")
    def valid(v):
        return isinstance(v,str) and 1<=len(v)<=256 and bool(v.strip()) and v.isprintable()
    if schema is not None and not valid(schema):
        raise ValueError("Invalid schema name")
    if isinstance(names,(str,bytes)):
        raise ValueError("Expected view inventory")
    try: rows=list(islice(names,maximum+1))
    except TypeError as exc: raise ValueError("Expected view inventory") from exc
    if not 1<=len(rows)<=maximum or any(not valid(v) for v in rows):
        raise ValueError("View names required")
    required=set(rows)
    available=set(inspect(db.engine).get_view_names(schema=schema))
    return {"present":sorted(required&available),"missing":sorted(required-available),"extra":sorted(available-required)}

def require_views(db,names,*,schema=None,maximum=1000,exact=False):
    if type(exact) is not bool:raise ValueError("Invalid view policy")
    result=view_inventory(db,names,schema=schema,maximum=maximum)
    if result["missing"]:raise ValueError("Required database views missing")
    if exact and result["extra"]:raise ValueError("Unexpected database views")
    return result["present"]

def view_names(db,*,schema=None):
    return tuple(sorted(set(inspect(db.engine).get_view_names(schema=schema))))

def validate_view_selection(names):
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names):raise ValueError("Invalid view selection")
    return tuple(names)

def missing_views(db,names,*,schema=None):
    return tuple(sorted(set(validate_view_selection(names))-set(view_names(db,schema=schema))))

def extra_views(db,names,*,schema=None):
    return tuple(sorted(set(view_names(db,schema=schema))-set(validate_view_selection(names))))

def view_definition(db,name,*,schema=None):
    if name not in view_names(db,schema=schema):raise LookupError("View unavailable")
    return inspect(db.engine).get_view_definition(name,schema=schema)

def definition_inventory(db,names,*,schema=None):
    names=validate_view_selection(names)
    inspector=inspect(db.engine);available=set(inspector.get_view_names(schema=schema))
    return {n:inspector.get_view_definition(n,schema=schema) if n in available else None for n in names}

def definition_mismatches(db,expected,*,schema=None):
    if not isinstance(expected,dict) or any(not isinstance(v,str) or not v for v in expected.values()):raise ValueError("Invalid definition contract")
    actual=definition_inventory(db,list(expected),schema=schema)
    return {n:{"expected":v,"actual":actual[n]} for n,v in expected.items() if v!=actual[n]}

def view_changes(previous,current):
    return {"added":tuple(sorted(current.keys()-previous.keys())),"removed":tuple(sorted(previous.keys()-current.keys())),"changed":tuple(sorted(n for n in current.keys()&previous.keys() if previous[n]!=current[n]))}

def view_report(db,names,*,schema=None):
    required=set(validate_view_selection(names));actual=set(view_names(db,schema=schema))
    return {"available":tuple(sorted(actual)),"missing":tuple(sorted(required-actual)),"extra":tuple(sorted(actual-required))}

def require_view_definitions(db,expected,*,schema=None):
    if definition_mismatches(db,expected,schema=schema):raise ValueError("View definitions differ")
    return True

def view_exists(db,name,*,schema=None):
    return name in view_names(db,schema=schema)

def view_count(db,*,schema=None):
    return len(view_names(db,schema=schema))

def views_with_prefix(db,prefix,*,schema=None):
    if not isinstance(prefix,str): raise ValueError('Invalid prefix')
    return tuple(n for n in view_names(db,schema=schema) if n.startswith(prefix))

def view_definition_digest(db,name,*,schema=None):
    import hashlib
    return hashlib.sha256(view_definition(db,name,schema=schema).encode('utf-8')).hexdigest()

def view_digest_inventory(db,names,*,schema=None):
    import hashlib
    return {n:None if v is None else hashlib.sha256(v.encode('utf-8')).hexdigest() for n,v in definition_inventory(db,names,schema=schema).items()}

def view_digest_mismatches(db,expected,*,schema=None):
    import re
    if not isinstance(expected,dict) or any(not isinstance(v,str) or not re.fullmatch(r'[0-9a-f]{64}',v) for v in expected.values()): raise ValueError('Invalid digest contract')
    actual=view_digest_inventory(db,list(expected),schema=schema)
    return {n:{'expected':v,'actual':actual[n]} for n,v in expected.items() if v!=actual[n]}

def require_view_digests(db,expected,*,schema=None):
    if view_digest_mismatches(db,expected,schema=schema): raise ValueError('View digest mismatch')
    return True

def view_coverage(db,names,*,schema=None):
    rows=view_inventory(db,names,schema=schema)
    return {'present':len(rows['present']),'missing':len(rows['missing']),'extra':len(rows['extra'])}

def view_release_ready(db,names,*,schema=None,exact=False):
    if type(exact) is not bool: raise ValueError('Invalid policy')
    rows=view_inventory(db,names,schema=schema)
    return not rows['missing'] and (not exact or not rows['extra'])

def view_snapshot(db,*,schema=None,maximum=100):
    if type(maximum) is not int or not 1<=maximum<=100: raise ValueError('Invalid snapshot budget')
    names=view_names(db,schema=schema)
    if len(names)>maximum: raise ValueError('View budget exceeded')
    return definition_inventory(db,list(names),schema=schema) if names else {}
