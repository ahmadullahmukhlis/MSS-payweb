def dependency_order(metadata):
    tables=list(metadata.sorted_tables)
    positions={table:i for i,table in enumerate(tables)}
    for table in tables:
        for fk in table.foreign_keys:
            parent=fk.column.table
            if parent is not table and parent in positions and positions[parent]>=positions[table] and not fk.use_alter:raise ValueError("Cyclic table dependencies require explicit migration order")
    return [table.fullname for table in tables]
