from dataclasses import dataclass
from sqlalchemy import inspect
from .database import Model
from .orm_tools import sync_call

@dataclass(frozen=True)
class Ref:
    node:str
    column:str="id"

def fixture_ref(node,column="id"):
    if not isinstance(node,str) or not node or not isinstance(column,str) or not column:raise ValueError("Invalid fixture reference")
    return Ref(node,column)

def fixture_node(model,values):
    if not isinstance(model,type) or not issubclass(model,Model) or not isinstance(values,dict):raise ValueError("Invalid fixture node")
    columns=set(inspect(model).column_attrs.keys())
    if not set(values)<=columns:raise ValueError("Unknown fixture field")
    return model,dict(values)

def fixture_dependencies(node):
    return frozenset(v.node for v in node[1].values() if isinstance(v,Ref))

def fixture_order(nodes):
    if not isinstance(nodes,dict) or len(nodes)>500 or any(not isinstance(k,str) or not k for k in nodes):raise ValueError("Invalid fixture graph")
    nodes={k:fixture_node(*v) for k,v in nodes.items()}
    result=[];visiting=set();done=set()
    def visit(name):
        if name in done:return
        if name in visiting or name not in nodes:raise ValueError("Cyclic or missing fixture reference")
        visiting.add(name)
        for dep in sorted(fixture_dependencies(nodes[name])):visit(dep)
        visiting.remove(name);done.add(name);result.append(name)
    for name in nodes:visit(name)
    return tuple(result)

def fixture_values(node,created):
    result={}
    for key,value in node[1].items():
        if isinstance(value,Ref):
            model=created[value.node]
            if value.column not in inspect(type(model)).column_attrs.keys():raise ValueError("Unknown reference column")
            result[key]=getattr(model,value.column)
        else:result[key]=value
    return result

def build_fixtures(session,nodes):
    order=fixture_order(nodes)
    created={}
    for name in order:
        model,values=fixture_node(*nodes[name])
        obj=model(**fixture_values((model,values),created))
        session.add(obj);session.flush()
        created[name]=obj
    return created

def transactional_fixtures(database,nodes,callback):
    with database.transaction() as session:
        return sync_call(callback,session,build_fixtures(session,nodes))

def fixture_savepoint(session,nodes):
    with session.begin_nested():return build_fixtures(session,nodes)

def fixture_identities(created):
    return {name:tuple(inspect(model).identity or ()) for name,model in created.items()}

def fixture_projection(created,fields):
    if not isinstance(fields,dict) or not set(fields)<=set(created):raise ValueError("Invalid projection")
    return {name:created[name].to_dict(include=columns) for name,columns in fields.items()}
