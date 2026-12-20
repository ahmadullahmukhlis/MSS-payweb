def _validate(record,fields):
    if not isinstance(record,dict) or not isinstance(fields,(list,tuple)) or len(fields)>10000 or any(not isinstance(k,str) for k in fields):
        raise ValueError("Invalid projection")
def select_fields(record,fields):
    _validate(record,fields)
    return {k:record[k] for k in fields if k in record}
def exclude_fields(record,fields):
    _validate(record,fields)
    excluded=set(fields)
    return {k:v for k,v in record.items() if k not in excluded}
def absent_fields(record,fields):
    _validate(record,fields)
    return tuple(k for k in dict.fromkeys(fields) if k not in record)
def projection_complete(record,fields):
    return not absent_fields(record,fields)
def strict_projection(record,fields):
    if not projection_complete(record,fields):
        raise ValueError("Missing projected fields")
    return select_fields(record,fields)
