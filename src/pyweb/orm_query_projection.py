def project_columns(statement, columns, requested):
    if isinstance(requested,str): raise TypeError("Expected field collection")
    fields=tuple(requested)
    if not fields or len(fields)>100 or len(set(fields))!=len(fields) or any(f not in columns for f in fields):
        raise ValueError("Invalid projection")
    return statement.with_only_columns(*(columns[f] for f in fields),maintain_column_froms=True)
