"""Inspect physical indexes for required ordered leading-column coverage."""
from .database_index_inventory import index_inventory

def index_coverage(db,table,requirements,*,schema=None):
    if not isinstance(requirements,dict) or not 1<=len(requirements)<=100:
        raise ValueError("Invalid index requirements")
    for name,columns in requirements.items():
        if not isinstance(name,str) or not name or not isinstance(columns,(tuple,list)) or not 1<=len(columns)<=32 or any(not isinstance(c,str) or not c for c in columns) or len(set(columns))!=len(columns):
            raise ValueError("Invalid column prefix")
    indexes=index_inventory(db,table,schema=schema)
    covered={}
    missing=[]
    for name,columns in requirements.items():
        matches=tuple(row["name"] for row in indexes if row["columns"][:len(columns)]==list(columns))
        if matches:
            covered[name]=matches
        else:
            missing.append(name)
    return {"covered":covered,"missing":tuple(missing)}
