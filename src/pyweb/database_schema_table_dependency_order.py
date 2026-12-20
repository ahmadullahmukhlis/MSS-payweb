def dependency_order(metadata):
    tables=list(metadata.sorted_tables)
    positions={table:i for i,table in enumerate(tables)}
    for table in tables:
        for fk in table.foreign_keys:
            parent=fk.column.table
            if parent is not table and parent in positions and positions[parent]>=positions[table] and not fk.use_alter:raise ValueError("Cyclic table dependencies require explicit migration order")
    return [table.fullname for table in tables]


def dependency_plan(metadata,*,maximum=1000,max_edges=10000):
    """Return creation and reverse drop order plus explicit deferred foreign keys."""
    if type(maximum) is not int or not 1<=maximum<=10000 or type(max_edges) is not int or not 1<=max_edges<=100000:
        raise ValueError("Invalid dependency budget")
    tables=list(metadata.tables.values())
    if len(tables)>maximum:raise ValueError("Table budget exceeded")
    if sum(len(t.foreign_keys) for t in tables)>max_edges:raise ValueError("Dependency budget exceeded")
    order=dependency_order(metadata)
    dependencies={}
    deferred=[]
    for table in sorted(tables,key=lambda t:t.fullname):
        parents=set()
        for fk in table.foreign_keys:
            parent=fk.column.table
            if parent is table:continue
            if fk.use_alter:
                deferred.append((table.fullname,fk.parent.name,parent.fullname))
            else:parents.add(parent.fullname)
        dependencies[table.fullname]=sorted(parents)
    return {"create":order,"drop":list(reversed(order)),"dependencies":dependencies,"deferred":sorted(deferred)}
