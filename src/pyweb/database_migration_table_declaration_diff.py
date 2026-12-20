from sqlalchemy import inspect
def compare_columns(db,metadata,*,schema=None,max_tables=100,include_extra_tables=False,max_columns=1000):
    if type(max_tables) is not int or not 1<=max_tables<=1000 or type(max_columns) is not int or not 1<=max_columns<=10000 or type(include_extra_tables) is not bool:
        raise ValueError("Invalid table policy")
    tables=[table for table in metadata.tables.values() if table.schema==schema]
    if len(tables)>max_tables:raise ValueError("Table limit exceeded")
    if any(len(table.c)>max_columns for table in tables):raise ValueError("Column limit exceeded")
    inspector=inspect(db.engine)
    existing=set(inspector.get_table_names(schema=schema))
    differences=[]
    for table in sorted(tables,key=lambda item:item.name):
        if table.name not in existing:
            differences.append({"table":table.name,"missing_table":True})
            continue
        expected={column.name for column in table.c}
        actual={column["name"] for column in inspector.get_columns(table.name,schema=schema)}
        if len(actual)>max_columns:raise ValueError("Column limit exceeded")
        missing=sorted(expected-actual)
        extra=sorted(actual-expected)
        if missing or extra:differences.append({"table":table.name,"missing_columns":missing,"extra_columns":extra})
    if include_extra_tables:
        if len(existing)>max_tables:raise ValueError("Table limit exceeded")
        differences.extend({"table":name,"extra_table":True} for name in sorted(existing-{table.name for table in tables}))
    return differences
