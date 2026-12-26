from sqlalchemy import inspect,update,Integer
from itertools import islice

def update_versioned(session,model,identity,version,changes,*,allowed,version_column="version",max_version=2**31-1):
    mapper=inspect(model)
    keys=mapper.primary_key
    if len(keys)!=1 or not isinstance(version_column,str) or version_column not in mapper.column_attrs:raise ValueError("Expected single key and version column")
    cols=mapper.column_attrs[version_column].columns
    if len(cols)!=1 or not isinstance(cols[0].type,Integer) or cols[0].primary_key:raise ValueError("Expected integer version column")
    if type(max_version) is not int or not 1<=max_version<2**63 or type(version) is not int or not 0<=version<max_version:raise ValueError("Invalid version")
    if isinstance(allowed,(str,bytes)):raise ValueError("Invalid allowed fields")
    fields=tuple(islice(allowed,1001))
    if len(fields)>1000 or any(not isinstance(k,str) or k not in mapper.column_attrs for k in fields):raise ValueError("Invalid allowed fields")
    permitted=set(fields)
    forbidden={mapper.get_property_by_column(keys[0]).key,version_column}
    if not isinstance(changes,dict) or not changes or any(k in forbidden or k not in permitted for k in changes):raise ValueError("Invalid update fields")
    for k,v in changes.items():
        mapped=mapper.column_attrs[k].columns
        if len(mapped)!=1 or (v is None and not mapped[0].nullable):raise ValueError("Invalid mapped field")
    column=getattr(model,version_column)
    result=session.execute(update(model).where(keys[0]==identity,column==version).values(**changes,**{version_column:version+1}))
    return result.rowcount==1

def versioned_update_contract(model,allowed,version_column='version'):
    mapper=inspect(model)
    if len(mapper.primary_key)!=1 or version_column not in mapper.column_attrs:raise ValueError("Invalid model")
    cols=mapper.column_attrs[version_column].columns
    if len(cols)!=1 or not isinstance(cols[0].type,Integer) or cols[0].primary_key:raise ValueError("Invalid version column")
    fields=tuple(islice(allowed,1001))
    forbidden={mapper.get_property_by_column(mapper.primary_key[0]).key,version_column}
    if not fields or len(fields)>1000 or any(not isinstance(k,str) or k not in mapper.column_attrs or k in forbidden for k in fields):raise ValueError("Invalid fields")
    return {"allowed":tuple(dict.fromkeys(fields)),"version_column":version_column}

def versioned_current(session,model,identity,contract):
    from sqlalchemy import select
    contract=versioned_update_contract(model,**contract);mapper=inspect(model)
    return session.scalar(select(getattr(model,contract["version_column"])).where(mapper.primary_key[0]==identity))

def versioned_require(session,model,identity,version,contract):
    if type(version) is not int or versioned_current(session,model,identity,contract)!=version:raise RuntimeError("Version conflict")
    return version

def versioned_batch_inventory(rows,contract):
    from copy import deepcopy
    rows=tuple(islice(rows,1001));seen=set()
    if len(rows)>1000:raise ValueError("Batch exceeds budget")
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"identity","version","changes"} or row["identity"] is None or row["identity"] in seen or type(row["version"]) is not int or not 0<=row["version"]<2**31-1 or not isinstance(row["changes"],dict) or not row["changes"] or not row["changes"].keys()<=set(contract["allowed"]):raise ValueError("Invalid update row")
        seen.add(row["identity"])
    return deepcopy(rows)

def versioned_batch_apply(session,model,rows,contract):
    contract=versioned_update_contract(model,**contract);rows=versioned_batch_inventory(rows,contract)
    with session.begin_nested():
        for row in rows:
            if not update_versioned(session,model,row["identity"],row["version"],row["changes"],**contract):raise RuntimeError("Version conflict")
    return {r["identity"]:r["version"]+1 for r in rows}

def versioned_batch_preflight(session,model,rows,contract):
    contract=versioned_update_contract(model,**contract)
    return tuple(r["identity"] for r in versioned_batch_inventory(rows,contract) if versioned_current(session,model,r["identity"],contract)!=r["version"])

def versioned_batch_transaction(db,model,rows,contract):
    with db.transaction() as session:return versioned_batch_apply(session,model,rows,contract)

def versioned_batch_authorized(session,model,rows,contract,*,actor,authorize):
    from .orm_tools import sync_call
    from copy import deepcopy
    contract=versioned_update_contract(model,**contract)
    rows=versioned_batch_inventory(rows,contract)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,r["identity"],deepcopy(r["changes"])) is not True for r in rows):raise PermissionError("Update denied")
    return versioned_batch_apply(session,model,rows,contract)

def versioned_batch_report(session,model,rows,contract):
    rows=versioned_batch_inventory(rows,contract);conflicts=versioned_batch_preflight(session,model,rows,contract)
    return {"count":len(rows),"conflicts":conflicts,"ready":not conflicts}

def versioned_batch_service(db,model,contract):
    contract=versioned_update_contract(model,**contract)
    return lambda rows:versioned_batch_transaction(db,model,rows,contract)
