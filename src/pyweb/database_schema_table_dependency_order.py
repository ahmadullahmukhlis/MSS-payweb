def dependency_order(metadata):
    tables=list(metadata.sorted_tables)
    positions={table:i for i,table in enumerate(tables)}
    for table in tables:
        for fk in table.foreign_keys:
            parent=fk.column.table
            if parent is not table and parent in positions and positions[parent]>=positions[table] and not fk.use_alter:raise ValueError("Cyclic table dependencies require explicit migration order")
    return [table.fullname for table in tables]

def dependency_edges(metadata,*,include_deferred=False):
    edges=set()
    for table in metadata.tables.values():
        for fk in table.foreign_keys:
            parent=fk.column.table
            if parent is not table and (include_deferred or not fk.use_alter):edges.add((parent.fullname,table.fullname))
    return tuple(sorted(edges))

def direct_parents(metadata,name):
    if name not in metadata.tables:raise KeyError(name)
    return tuple(parent for parent,child in dependency_edges(metadata) if child==name)

def direct_children(metadata,name):
    if name not in metadata.tables:raise KeyError(name)
    return tuple(child for parent,child in dependency_edges(metadata) if parent==name)

def root_tables(metadata):
    children={child for parent,child in dependency_edges(metadata)}
    return tuple(sorted(set(metadata.tables)-children))

def leaf_tables(metadata):
    parents={parent for parent,child in dependency_edges(metadata)}
    return tuple(sorted(set(metadata.tables)-parents))

def ancestor_tables(metadata,name):
    if name not in metadata.tables:raise KeyError(name)
    edges=dependency_edges(metadata);seen={name};pending=[name]
    while pending:
        child=pending.pop()
        for parent,target in edges:
            if target==child and parent not in seen:seen.add(parent);pending.append(parent)
    return tuple(sorted(seen-{name}))

def descendant_tables(metadata,name):
    if name not in metadata.tables:raise KeyError(name)
    edges=dependency_edges(metadata);seen={name};pending=[name]
    while pending:
        parent=pending.pop()
        for source,child in edges:
            if source==parent and child not in seen:seen.add(child);pending.append(child)
    return tuple(sorted(seen-{name}))

def drop_order(metadata):
    return tuple(reversed(dependency_order(metadata)))

def selected_order(metadata,names):
    selected=set(names)
    if not selected<=metadata.tables.keys():raise ValueError("Unknown tables")
    for name in tuple(selected):selected.update(ancestor_tables(metadata,name))
    return tuple(name for name in dependency_order(metadata) if name in selected)

def dependency_report(metadata):
    return {"create_order":tuple(dependency_order(metadata)),"drop_order":drop_order(metadata),"edges":dependency_edges(metadata),"roots":root_tables(metadata),"leaves":leaf_tables(metadata)}
