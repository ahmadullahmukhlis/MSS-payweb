from sqlalchemy import inspect
def compare_columns(db,metadata,*,schema=None,max_tables=100):
    if type(max_tables) is not int or not 1<=max_tables<=1000:raise ValueError("Invalid table limit")
    tables=[table for table in metadata.tables.values() if table.schema==schema]
    if len(tables)>max_tables:raise ValueError("Table limit exceeded")
    inspector=inspect(db.engine)
    existing=set(inspector.get_table_names(schema=schema))
    differences=[]
    for table in sorted(tables,key=lambda item:item.name):
        if table.name not in existing:
            differences.append({"table":table.name,"missing_table":True})
            continue
        expected=set(table.c.keys())
        actual={column["name"] for column in inspector.get_columns(table.name,schema=schema)}
        missing=sorted(expected-actual)
        extra=sorted(actual-expected)
        if missing or extra:differences.append({"table":table.name,"missing_columns":missing,"extra_columns":extra})
    return differences
