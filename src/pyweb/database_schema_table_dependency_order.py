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
