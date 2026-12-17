from sqlalchemy import inspect
def require_views(db,names,*,schema=None):
    required=set(names)
    if not required or any(not isinstance(n,str) or not n for n in required):raise ValueError("View names required")
    available=set(inspect(db.engine).get_view_names(schema=schema))
    if not required<=available:raise ValueError("Required database views missing")
    return sorted(required)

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

