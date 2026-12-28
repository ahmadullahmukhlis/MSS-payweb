from sqlalchemy import MetaData
from heapq import heappush,heappop
from collections.abc import Mapping
from itertools import islice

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
    if not isinstance(metadata,MetaData) or type(maximum) is not int or not 1<=maximum<=10000 or type(max_edges) is not int or not 1<=max_edges<=100000:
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

def _adjacency(metadata):
    parents={name:set() for name in metadata.tables}
    children={name:set() for name in metadata.tables}
    for parent,child in dependency_edges(metadata):
        if parent in parents and child in children:
            parents[child].add(parent)
            children[parent].add(child)
    return parents,children

def _closure(adjacency,roots):
    seen=set(roots)
    pending=list(seen)
    while pending:
        for neighbor in adjacency[pending.pop()]:
            if neighbor not in seen:
                seen.add(neighbor);pending.append(neighbor)
    return seen

def ancestor_tables(metadata,name):
    if name not in metadata.tables:raise KeyError(name)
    parents,_=_adjacency(metadata)
    return tuple(sorted(_closure(parents,(name,))-{name}))

def descendant_tables(metadata,name):
    if name not in metadata.tables:raise KeyError(name)
    _,children=_adjacency(metadata)
    return tuple(sorted(_closure(children,(name,))-{name}))

def drop_order(metadata):
    return tuple(reversed(dependency_order(metadata)))

def _selection(metadata,names):
    if isinstance(names,(str,bytes,Mapping)):raise ValueError("Expected table names")
    try:raw=tuple(islice(iter(names),1001))
    except TypeError:raise ValueError("Expected table names") from None
    if len(raw)>1000 or any(not isinstance(n,str) or n not in metadata.tables for n in raw):raise ValueError("Invalid table selection")
    return set(raw)

def selected_order(metadata,names):
    selected=_selection(metadata,names)
    parents,_=_adjacency(metadata)
    selected=_closure(parents,selected)
    return tuple(name for name in dependency_order(metadata) if name in selected)

def dependency_report(metadata):
    return {"create_order":tuple(dependency_order(metadata)),"drop_order":drop_order(metadata),"edges":dependency_edges(metadata),"roots":root_tables(metadata),"leaves":leaf_tables(metadata)}


def dependency_levels(metadata):
    order=dependency_order(metadata);levels={}
    parents,_=_adjacency(metadata)
    for name in order:
        levels[name]=1+max((levels[p] for p in parents[name]),default=-1)
    return levels


def parallel_creation_batches(metadata):
    levels=dependency_levels(metadata)
    return tuple(tuple(n for n in levels if levels[n]==level) for level in sorted(set(levels.values())))


def parallel_drop_batches(metadata):
    return tuple(reversed(parallel_creation_batches(metadata)))


def dependency_depth(metadata):
    return max(dependency_levels(metadata).values(),default=-1)+1


def dependency_paths(metadata,source,target,*,maximum=1000):
    if source not in metadata.tables or target not in metadata.tables or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid dependency path')
    dependency_order(metadata)
    _,adj=_adjacency(metadata)
    result=[];visited=1
    path=[source];stack=[iter(sorted(adj[source]))]
    if source==target:return ((source,),)
    while stack:
        node=next(stack[-1],None)
        if node is None:
            stack.pop();path.pop();continue
        visited+=1
        if visited>maximum:raise ValueError("Traversal budget exceeded")
        if node==target:result.append((*path,node));continue
        path.append(node);stack.append(iter(sorted(adj[node])))
    return tuple(result)


def dependency_changes(previous,current):
    a,b=map(lambda x:set(dependency_edges(x)),(previous,current))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}


def dependency_is_valid(metadata,order):
    if not isinstance(order,(tuple,list)) or len(order)!=len(metadata.tables) or any(not isinstance(n,str) for n in order) or set(order)!=metadata.tables.keys():return False
    positions={name:i for i,name in enumerate(order)}
    return all(positions[a]<positions[b] for a,b in dependency_edges(metadata) if a in positions and b in positions)


def require_dependency_order(metadata,order):
    if not dependency_is_valid(metadata,order): raise ValueError('Invalid dependency order')
    return tuple(order)


def dependency_affected(metadata,changed):
    selected=_selection(metadata,changed)
    _,children=_adjacency(metadata)
    affected=_closure(children,selected)
    return tuple(n for n in dependency_order(metadata) if n in affected)

def dependency_release_plan(metadata,changed):
    rows=dependency_affected(metadata,changed)
    return {'create':rows,'drop':tuple(reversed(rows)),'levels':{n:v for n,v in dependency_levels(metadata).items() if n in rows}}

def dependency_migration_waves(metadata,changed):
    """Plan dependent-table rollout waves and reverse-order rollback waves.

    Prerequisites outside the affected inventory must already exist. Waves
    express graph ordering only, not permission to run concurrent DDL.
    """
    affected=dependency_affected(metadata,changed)
    parents,_=_adjacency(metadata)
    selected=set(affected);levels={}
    for name in affected:
        levels[name]=1+max((levels[p] for p in parents[name] if p in selected),default=-1)
    groups={}
    for name,level in levels.items():groups.setdefault(level,[]).append(name)
    waves=tuple(tuple(sorted(groups[level])) for level in sorted(groups))
    prerequisites=tuple(sorted({p for name in affected for p in parents[name] if p not in selected}))
    return {"apply":waves,"rollback":tuple(reversed(waves)),"prerequisites":prerequisites}
