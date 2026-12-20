from sqlalchemy import update

class ConcurrentUpdateError(RuntimeError):
    pass

def optimistic_update(session, model, identity, expected_version, values, *, version_field="version"):
    if type(expected_version) is not int or expected_version<0 or not identity or not values:
        raise ValueError("Invalid update")
    if version_field in values or set(identity)&set(values):
        raise ValueError("Identity and version cannot be assigned")
    if version_field in identity:
        raise ValueError("Version cannot be identity")
    version=getattr(model,version_field)
    statement=update(model).where(*(getattr(model,k)==v for k,v in identity.items()),version==expected_version).values(**values,**{version_field:expected_version+1})
    result=session.execute(statement)
    if result.rowcount!=1:
        raise ConcurrentUpdateError("Expected exactly one matching row; roll back transaction")
    return expected_version+1
