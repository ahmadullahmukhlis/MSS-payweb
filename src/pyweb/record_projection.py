from collections.abc import Mapping
def project_record(record, fields, *, strict=True):
    if not isinstance(record,Mapping) or isinstance(fields,str): raise TypeError("Invalid projection")
    fields=tuple(fields)
    if any(not isinstance(k,str) for k in fields) or len(set(fields))!=len(fields): raise ValueError("Invalid fields")
    if strict and any(k not in record for k in fields): raise KeyError("Missing field")
    return {k:record[k] for k in fields if k in record}
