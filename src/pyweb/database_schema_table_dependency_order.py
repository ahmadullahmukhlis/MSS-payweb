from sqlalchemy import MetaData
from heapq import heappush,heappop

def dependency_order(metadata,*,max_tables=1000):
    if not isinstance(metadata,MetaData) or type(max_tables) is not int or not 1<=max_tables<=10000:raise ValueError("Invalid dependency policy")
    tables=dict(metadata.tables)
    if len(tables)>max_tables:raise ValueError("Table limit exceeded")
    dependencies={name:set() for name in tables}
    children={name:set() for name in tables}
    for name,table in tables.items():
        for fk in table.foreign_keys:
            if fk.use_alter or fk.constraint.use_alter:continue
            parent=fk.column.table.fullname
            if parent!=name and parent in tables:
                dependencies[name].add(parent)
                children[parent].add(name)
    ready=[]
    for name,parents in dependencies.items():
        if not parents:heappush(ready,name)
    result=[]
    while ready:
        name=heappop(ready);result.append(name)
        for child in children[name]:
            dependencies[child].remove(name)
            if not dependencies[child]:heappush(ready,child)
    if len(result)!=len(tables):raise ValueError("Cyclic table dependencies require explicit migration order")
    return result

def dependency_plan(metadata,*,maximum=1000,max_edges=10000):
    """Return creation and reverse drop order plus explicit deferred foreign keys."""
    if type(maximum) is not int or not 1<=maximum<=10000 or type(max_edges) is not int or not 1<=max_edges<=100000:
        raise ValueError("Invalid dependency budget")
    tables=list(metadata.tables.values())
    if len(tables)>maximum:raise ValueError("Table budget exceeded")
    if sum(len(t.foreign_keys) for t in tables)>max_edges:raise ValueError("Dependency budget exceeded")
    order=dependency_order(metadata,max_tables=maximum)
    dependencies={}
    deferred=[]
    for table in sorted(tables,key=lambda t:t.fullname):
        parents=set()
        for fk in table.foreign_keys:
            parent=fk.column.table
            if parent is table:continue
            if fk.use_alter or fk.constraint.use_alter:
                deferred.append((table.fullname,fk.parent.name,parent.fullname))
            else:parents.add(parent.fullname)
        dependencies[table.fullname]=sorted(parents)
    return {"create":order,"drop":list(reversed(order)),"dependencies":dependencies,"deferred":sorted(deferred)}

def dependency_edges(metadata,*,include_deferred=False):
    if not isinstance(metadata,MetaData) or type(include_deferred) is not bool or len(metadata.tables)>1000 or sum(len(t.foreign_keys) for t in metadata.tables.values())>10000:raise ValueError("Invalid dependency graph")
    edges=set()
    for table in metadata.tables.values():
        for fk in table.foreign_keys:
            parent=fk.column.table
            if parent is not table and (include_deferred or not (fk.use_alter or fk.constraint.use_alter)):edges.add((parent.fullname,table.fullname))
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
    from itertools import islice
    if isinstance(names,(str,bytes)):raise ValueError("Expected table names")
    raw=tuple(islice(names,1001))
    if len(raw)>1000:raise ValueError("Selection exceeds budget")
    selected=set(raw)
    if not selected<=metadata.tables.keys():raise ValueError("Unknown tables")
    for name in tuple(selected):selected.update(ancestor_tables(metadata,name))
    return tuple(name for name in dependency_order(metadata) if name in selected)

def dependency_report(metadata):
    return {"create_order":tuple(dependency_order(metadata)),"drop_order":drop_order(metadata),"edges":dependency_edges(metadata),"roots":root_tables(metadata),"leaves":leaf_tables(metadata)}
