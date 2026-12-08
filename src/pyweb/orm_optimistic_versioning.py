from sqlalchemy import inspect,update

def update_versioned(session,model,identity,version,changes,*,allowed,version_column="version"):
    mapper=inspect(model)
    keys=mapper.primary_key
    if len(keys)!=1 or version_column not in mapper.column_attrs:raise ValueError("Expected single key and version column")
    if type(version) is not int or version<0:raise ValueError("Invalid version")
    forbidden={mapper.get_property_by_column(keys[0]).key,version_column}
    if not changes or any(k in forbidden or k not in allowed or k not in mapper.column_attrs for k in changes):raise ValueError("Invalid update fields")
    column=getattr(model,version_column)
    result=session.execute(update(model).where(keys[0]==identity,column==version).values(**changes,**{version_column:version+1}))
    return result.rowcount==1
