def project(record,requested,*,allowed,required=()):
    allowed=frozenset(allowed)
    required=tuple(dict.fromkeys(required))
    requested=tuple(dict.fromkeys(requested))
    if len(requested)>100 or not set(required)<=allowed or not set(requested)<=allowed:raise ValueError("Invalid projection")
    fields=tuple(dict.fromkeys((*required,*requested)))
    return {name:record[name] for name in fields if name in record}
