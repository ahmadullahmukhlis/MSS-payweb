from sqlalchemy import update,inspect
def versioned_update(session,model,identity,expected,values,*,allowed,version="version"):
    mapper=inspect(model)
    if len(mapper.primary_key)!=1 or version not in mapper.column_attrs:raise ValueError("Single key and mapped version required")
    pk=mapper.primary_key[0]
    pk_name=mapper.get_property_by_column(pk).key
    if type(expected) is not int or expected<0 or not values or not set(values)<=set(allowed) or set(values)&{pk_name,version} or not set(values)<=set(mapper.column_attrs.keys()):raise ValueError("Invalid update")
    stmt=update(model).where(pk==identity,getattr(model,version)==expected).values(**values,**{version:expected+1})
    return session.execute(stmt).rowcount==1
