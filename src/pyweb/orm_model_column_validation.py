from sqlalchemy import inspect

def validate_attributes(model,values,*,allowed,required=()):
    mapper=inspect(model)
    permitted=set(allowed)
    mandatory=set(required)
    if not mandatory<=permitted or not permitted<=set(mapper.column_attrs.keys()):raise ValueError("Invalid field policy")
    if not isinstance(values,dict) or not set(values)<=permitted or not mandatory<=set(values):raise ValueError("Invalid attributes")
    for key,value in values.items():
        columns=mapper.column_attrs[key].columns
        if len(columns)!=1:raise ValueError("Unsupported mapped field")
        if value is None and not columns[0].nullable:raise ValueError("Null not permitted")
    return dict(values)
