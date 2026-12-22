from dataclasses import dataclass
import re
from collections.abc import Mapping
from copy import deepcopy

@dataclass(frozen=True)
class BatchOperation:
    operation_id:str
    action:str
    data:dict

def validate_batch(operations, allowed_actions, *, maximum=50):
    if not isinstance(operations,(list,tuple)) or type(maximum) is not int or not 1<=maximum<=1000 or len(operations)>maximum:
        raise ValueError("Invalid batch size")
    result=[]
    seen=set()
    for row in operations:
        if not isinstance(row,Mapping) or set(row)!={"id","action","data"}:
            raise ValueError("Invalid operation shape")
        key,action,data=row["id"],row["action"],row["data"]
        if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",key) or key in seen:
            raise ValueError("Invalid operation identifier")
        if not isinstance(action,str) or action not in allowed_actions or not isinstance(data,dict):
            raise ValueError("Invalid operation")
        seen.add(key)
        result.append(BatchOperation(key,action,deepcopy(data)))
    return tuple(result)

def operation_document(operation):
    if not isinstance(operation,BatchOperation): raise TypeError("Expected operation")
    return {"id":operation.operation_id,"action":operation.action,"data":deepcopy(operation.data)}

def operation_index(operations,allowed_actions,*,maximum=50):
    return {op.operation_id:op for op in validate_batch(operations,allowed_actions,maximum=maximum)}

def operation_groups(operations,allowed_actions,*,maximum=50):
    result={}
    for op in validate_batch(operations,allowed_actions,maximum=maximum): result.setdefault(op.action,[]).append(op)
    return {key:tuple(rows) for key,rows in result.items()}

def operation_counts(operations,allowed_actions,*,maximum=50):
    return {k:len(v) for k,v in operation_groups(operations,allowed_actions,maximum=maximum).items()}

def operation_select(operations,allowed_actions,identifiers,*,maximum=50):
    if not isinstance(identifiers,(list,tuple)) or len(identifiers)>maximum: raise ValueError("Invalid operation selection")
    index=operation_index(operations,allowed_actions,maximum=maximum)
    return tuple(index[k] for k in dict.fromkeys(identifiers))

def operation_validate_data(operations,validators,*,maximum=50):
    from .orm_tools import sync_call
    if not isinstance(validators,Mapping) or any(not callable(v) for v in validators.values()): raise ValueError("Invalid validators")
    rows=validate_batch(operations,validators,maximum=maximum)
    result=[]
    for row in rows:
        value=sync_call(validators[row.action],deepcopy(row.data))
        if not isinstance(value,dict): raise ValueError("Expected validated mapping")
        result.append(BatchOperation(row.operation_id,row.action,deepcopy(value)))
    return tuple(result)

def operation_authorize(operations,handlers,actor,authorize,*,maximum=50):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or not isinstance(handlers,Mapping) or any(not callable(v) for v in handlers.values()): raise ValueError("Invalid execution policy")
    rows=validate_batch(operations,handlers,maximum=maximum)
    if any(sync_call(authorize,actor,row.action,deepcopy(row.data)) is not True for row in rows): raise PermissionError("Batch denied")
    return rows

def operation_execute(operations,handlers,actor,authorize,*,maximum=50):
    from .orm_tools import sync_call
    rows=operation_authorize(operations,handlers,actor,authorize,maximum=maximum)
    return tuple({"id":row.operation_id,"result":sync_call(handlers[row.action],actor,deepcopy(row.data))} for row in rows)

def operation_execute_transaction(db,operations,handlers,actor,authorize,*,maximum=50):
    from .orm_tools import sync_call
    rows=operation_authorize(operations,handlers,actor,authorize,maximum=maximum)
    with db.transaction() as session:
        return tuple({"id":row.operation_id,"result":sync_call(handlers[row.action],session,actor,deepcopy(row.data))} for row in rows)

def operation_plan(operations,allowed_actions,*,maximum=50):
    rows=validate_batch(operations,allowed_actions,maximum=maximum)
    return {"count":len(rows),"ids":tuple(r.operation_id for r in rows),"actions":tuple(dict.fromkeys(r.action for r in rows))}

def operation_dependency_graph(operations,actions,dependencies,*,maximum=50):
    from .queue_job_dependency_graph import normalized_graph
    rows=operation_index(operations,actions,maximum=maximum)
    if not isinstance(dependencies,dict) or dependencies.keys()!=rows.keys():raise ValueError("Dependency inventory mismatch")
    return normalized_graph(dependencies)

def operation_dependency_order(operations,actions,dependencies,**options):
    from .queue_job_dependency_graph import dependency_order
    return dependency_order(operation_dependency_graph(operations,actions,dependencies,**options))

def operation_dependency_plan(operations,actions,dependencies,**options):
    from .queue_job_dependency_graph import dependency_layers
    graph=operation_dependency_graph(operations,actions,dependencies,**options)
    return {"order":operation_dependency_order(operations,actions,dependencies,**options),"layers":dependency_layers(graph)}

def operation_dependency_prepare(operations,validators,dependencies,*,maximum=50):
    rows=operation_validate_data(operations,validators,maximum=maximum)
    documents=tuple(map(operation_document,rows))
    return operation_dependency_graph(documents,validators,dependencies,maximum=maximum),{r.operation_id:r for r in rows}

def operation_dependency_execute(db,operations,validators,handlers,dependencies,*,actor,authorize,maximum=50):
    from .orm_tools import sync_call
    from .queue_job_dependency_graph import dependency_order
    graph,rows=operation_dependency_prepare(operations,validators,dependencies,maximum=maximum)
    if not isinstance(handlers,dict) or handlers.keys()!=validators.keys() or any(not callable(v) for v in handlers.values()):raise ValueError("Invalid handlers")
    operation_authorize(tuple(map(operation_document,rows.values())),handlers,actor,authorize,maximum=maximum)
    results={}
    with db.transaction() as session:
        for key in dependency_order(graph):
            row=rows[key];results[key]=sync_call(handlers[row.action],session,actor,deepcopy(row.data),{k:deepcopy(results[k]) for k in graph[key]})
    return results

def operation_dependency_targets(operations,actions,dependencies,targets,**options):
    from .queue_job_dependency_graph import job_subgraph
    graph=operation_dependency_graph(operations,actions,dependencies,**options)
    return job_subgraph(graph,targets)

def operation_dependency_blocked(operations,actions,dependencies,failed,**options):
    from .queue_job_dependency_graph import blocked_jobs
    return blocked_jobs(operation_dependency_graph(operations,actions,dependencies,**options),failed)

def operation_dependency_ready(operations,actions,dependencies,completed,**options):
    from .queue_job_dependency_graph import ready_jobs
    return ready_jobs(operation_dependency_graph(operations,actions,dependencies,**options),completed)

def operation_dependency_response(results,expected):
    if not isinstance(results,dict) or set(results)!=set(expected):raise ValueError("Incomplete result inventory")
    return {"results":[{"id":k,"result":results[k]} for k in expected]}

def operation_dependency_service(db,validators,handlers,authorize):
    if not callable(authorize):raise TypeError("Expected authorization")
    return lambda operations,dependencies,actor:operation_dependency_execute(db,operations,validators,handlers,dependencies,actor=actor,authorize=authorize)
