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
