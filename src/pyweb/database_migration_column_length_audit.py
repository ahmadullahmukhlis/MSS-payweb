from sqlalchemy import inspect
def verify_lengths(db,table,expected,*,schema=None):
    columns={c["name"]:getattr(c["type"],"length",None) for c in inspect(db.engine).get_columns(table,schema=schema)}
    for name,length in expected.items():
        if type(length) is not int or length<1:raise ValueError("Invalid expected length")
        if columns.get(name)!=length:raise ValueError("Column length mismatch: "+name)
    return {n:columns[n] for n in expected}

def length_inventory(db,table,*,schema=None):
    return {c["name"]:getattr(c["type"],"length",None) for c in inspect(db.engine).get_columns(table,schema=schema)}

def declared_lengths(inventory):
    return {n:v for n,v in inventory.items() if type(v) is int and v>0}

def unspecified_lengths(inventory):
    return tuple(sorted(set(inventory)-set(declared_lengths(inventory))))

def length_mismatches(inventory,expected):
    if not isinstance(expected,dict) or any(type(v) is not int or v<1 for v in expected.values()):raise ValueError("Invalid length contract")
    return {n:{"expected":v,"actual":inventory.get(n)} for n,v in expected.items() if inventory.get(n)!=v}

def length_changes(previous,current):
    return {n:{"before":previous.get(n),"after":current.get(n)} for n in sorted(previous.keys()|current.keys()) if previous.get(n)!=current.get(n) or (n in previous)!=(n in current)}

def shortened_columns(previous,current):
    a=declared_lengths(previous);b=declared_lengths(current)
    return tuple(sorted(n for n in a.keys()&b.keys() if b[n]<a[n]))

def newly_bounded_columns(previous,current):
    return tuple(sorted(n for n in unspecified_lengths(previous) if n in declared_lengths(current)))

def validate_text_lengths(values,limits):
    lengths=declared_lengths(limits)
    if not isinstance(values,dict):raise ValueError("Expected mapping")
    return {n:{"length":len(v),"maximum":lengths[n]} for n,v in values.items() if n in lengths and isinstance(v,str) and len(v)>lengths[n]}

def length_report(db,table,expected,*,schema=None):
    inventory=length_inventory(db,table,schema=schema)
    return {"inventory":inventory,"mismatches":length_mismatches(inventory,expected),"unspecified":unspecified_lengths(inventory)}

def require_length_report(db,table,expected,*,schema=None):
    report=length_report(db,table,expected,schema=schema)
    if report["mismatches"]:raise ValueError("Column length mismatch")
    return report

