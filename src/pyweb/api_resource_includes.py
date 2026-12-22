def parse_includes(value, allowed, *, maximum=20, max_depth=3):
    if not isinstance(value,str) or type(maximum) is not int or maximum<1 or type(max_depth) is not int or max_depth<1:
        raise ValueError("Invalid includes")
    if not value.strip(): return ()
    if len(value)>16384:raise ValueError('Includes exceed budget')
    paths=tuple(part.strip() for part in value.split(',',maximum))
    if len(paths)>maximum or len(set(paths))!=len(paths):
        raise ValueError("Duplicate or excessive includes")
    for path in paths:
        segments=path.split(".")
        if len(segments)>max_depth or any(not segment.isidentifier() for segment in segments) or path not in allowed:
            raise ValueError("Unsupported include")
    return paths

def include_tree(paths,*,maximum=100,max_depth=8):
    from itertools import islice
    if isinstance(paths,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000 or type(max_depth) is not int or not 1<=max_depth<=32:raise ValueError('Invalid tree policy')
    paths=tuple(islice(paths,maximum+1))
    if len(paths)>maximum:raise ValueError('Too many includes')
    tree={}
    for path in paths:
        if not isinstance(path,str) or len(path)>1024:raise ValueError('Invalid include')
        segments=path.split('.')
        if len(segments)>max_depth or any(not segment.isidentifier() for segment in segments):raise ValueError('Invalid include')
        node=tree
        for segment in segments:
            node=node.setdefault(segment,{})
    return tree

def include_header(paths,allowed,*,maximum=20,max_depth=3):
    from itertools import islice
    if isinstance(paths,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid include inventory")
    rows=tuple(islice(paths,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,str) or "," in v or v!=v.strip() for v in rows): raise ValueError("Invalid include inventory")
    value=",".join(rows)
    parse_includes(value,allowed,maximum=maximum,max_depth=max_depth)
    return value

def include_union(left,right,allowed):
    return include_header(dict.fromkeys((*parse_includes(left,allowed),*parse_includes(right,allowed))),allowed)

def include_difference(left,right,allowed):
    excluded=set(parse_includes(right,allowed))
    return include_header((v for v in parse_includes(left,allowed) if v not in excluded),allowed)

def include_roots(value,allowed):
    return tuple(dict.fromkeys(v.split(".")[0] for v in parse_includes(value,allowed)))

def include_ancestors(value,allowed):
    result={}
    for path in parse_includes(value,allowed):
        parts=path.split(".")
        result[path]=tuple(".".join(parts[:n]) for n in range(1,len(parts)))
    return result

def include_require(value,allowed,required):
    paths=parse_includes(value,allowed)
    needed=parse_includes(include_header(required,allowed),allowed)
    if not set(needed)<=set(paths): raise ValueError("Required includes missing")
    return paths

def include_from_headers(values,allowed):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError("Expected headers")
    rows=tuple(islice(values,2))
    if len(rows)>1: raise ValueError("Ambiguous includes")
    return parse_includes(rows[0] if rows else "",allowed)

def include_plan(value,allowed):
    paths=parse_includes(value,allowed)
    return {"paths":paths,"tree":include_tree(paths),"roots":include_roots(value,allowed)}

def include_project(resource,value,allowed,*,maximum=1000):
    from collections.abc import Mapping
    if not isinstance(resource,Mapping) or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid projection")
    tree=include_tree(parse_includes(value,allowed))
    budget=maximum
    def project(node,selection):
        nonlocal budget
        budget-=1
        if budget<0: raise ValueError("Include budget exceeded")
        if node is None: return None
        if isinstance(node,(list,tuple)):
            if len(node)>budget: raise ValueError("Include budget exceeded")
            return [project(row,selection) for row in node]
        if not isinstance(node,Mapping): raise ValueError("Expected relationship mapping")
        return {k:project(node[k],v) if v else node[k] for k,v in selection.items() if k in node}
    return project(resource,tree)

def include_dependency(allowed):
    from fastapi import Request,HTTPException
    from itertools import islice
    if isinstance(allowed,(str,bytes)): raise ValueError("Expected allowlist")
    allowed=tuple(islice(allowed,1001))
    if len(allowed)>1000: raise ValueError("Allowlist budget exceeded")
    def dependency(request:Request):
        try: return include_from_headers(request.query_params.getlist("include"),allowed)
        except ValueError: raise HTTPException(400,"Invalid includes") from None
    return dependency

def include_loader_registry(loaders):
    if not isinstance(loaders,dict) or not 1<=len(loaders)<=1000 or any(not callable(v) for v in loaders.values()):raise ValueError("Invalid loader registry")
    for key in loaders:
        include_tree([key],max_depth=8)
        parts = key.split(".")
        if any(".".join(parts[:i]) not in loaders for i in range(1, len(parts))):
            raise ValueError("Missing ancestor loader")
    return dict(loaders)

def include_expanded_paths(value,loaders,*,maximum=20):
    registry=include_loader_registry(loaders)
    requested=parse_includes(value,registry,maximum=maximum,max_depth=8)
    expanded=set()
    for path in requested:
        parts=path.split(".")
        expanded.update(".".join(parts[:i]) for i in range(1,len(parts)+1))
    if len(expanded)>maximum:raise ValueError("Expanded include budget exceeded")
    return tuple(sorted(expanded,key=lambda k:(k.count("."),k)))

def include_authorized_paths(value,loaders,*,actor,authorize,maximum=20):
    from .orm_tools import sync_call
    paths=include_expanded_paths(value,loaders,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,path) is not True for path in paths):raise PermissionError("Include denied")
    return paths

def include_load_value(loader,record):
    from .orm_tools import sync_call
    from collections.abc import Mapping
    value=sync_call(loader,record)
    if value is None:return None
    if isinstance(value,Mapping):return dict(value)
    if isinstance(value,(list,tuple)) and len(value)<=1000 and all(isinstance(v,Mapping) for v in value):return [dict(v) for v in value]
    raise ValueError("Invalid relationship representation")

def include_resolve(record,value,loaders,*,actor,authorize,maximum=20,max_nodes=1000):
    from collections.abc import Mapping
    if not isinstance(record,Mapping) or type(max_nodes) is not int or not 1<=max_nodes<=10000:raise ValueError("Invalid resource")
    registry=include_loader_registry(loaders)
    paths=include_authorized_paths(value,registry,actor=actor,authorize=authorize,maximum=maximum)
    remaining=max_nodes
    def visit(row,tree,prefix=""):
        nonlocal remaining
        remaining-=1
        if remaining<0:raise ValueError("Include node budget exceeded")
        out={}
        for name,children in tree.items():
            path=prefix+name
            relation=include_load_value(registry[path],row)
            if isinstance(relation,list):
                if len(relation)>remaining:raise ValueError("Include node budget exceeded")
                out[name]=[{**v,**visit(v,children,path+".")} for v in relation]
            elif relation is None:out[name]=None
            else:out[name]={**relation,**visit(relation,children,path+".")}
        return out
    return visit(record,include_tree(paths,max_depth=8))

def include_resolve_batch(records,value,loaders,*,actor,authorize,maximum=20,max_records=100,max_nodes=1000):
    from itertools import islice
    if type(max_records) is not int or not 1<=max_records<=500:raise ValueError("Invalid resource budget")
    rows=tuple(islice(records,max_records+1))
    if len(rows)>max_records:raise ValueError("Resource budget exceeded")
    return tuple(include_resolve(row,value,loaders,actor=actor,authorize=authorize,maximum=maximum,max_nodes=max_nodes) for row in rows)

def include_registry_report(loaders):
    registry=include_loader_registry(loaders)
    return {"paths":tuple(registry),"depth":max(k.count(".")+1 for k in registry)}

def include_plan_authorized(value,loaders,*,actor,authorize,maximum=20):
    paths=include_authorized_paths(value,loaders,actor=actor,authorize=authorize,maximum=maximum)
    return {"paths":paths,"tree":include_tree(paths,max_depth=8)}

def include_resolver(loaders,authorize,*,maximum=20,max_nodes=1000):
    registry=include_loader_registry(loaders)
    return lambda actor,record,value:include_resolve(record,value,registry,actor=actor,authorize=authorize,maximum=maximum,max_nodes=max_nodes)

def include_response(record,value,loaders,*,actor,authorize,maximum=20,max_nodes=1000):
    from starlette.responses import JSONResponse
    from fastapi.encoders import jsonable_encoder
    return JSONResponse(jsonable_encoder({"data":dict(record),"included":include_resolve(record,value,loaders,actor=actor,authorize=authorize,maximum=maximum,max_nodes=max_nodes)}),headers={"Cache-Control":"no-store"})

def include_loader_contract(loaders):
    if not isinstance(loaders,dict) or not 1<=len(loaders)<=100 or any(not callable(v) for v in loaders.values()):raise ValueError("Invalid loaders")
    include_tree(loaders)
    return dict(loaders)

def include_loader_paths(value,loaders):
    return parse_includes(value,include_loader_contract(loaders))

def include_loader_authorize(value,loaders,*,actor,authorize):
    from .orm_tools import sync_call
    paths=include_loader_paths(value,loaders)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,path) is not True for path in paths):raise PermissionError("Include denied")
    return paths

def include_loader_fields(fields,paths):
    from .event_payload_projection import projection_schema
    if not isinstance(fields,dict) or not set(paths)<=fields.keys():raise ValueError("Missing projection")
    return {k:projection_schema(fields[k]) for k in paths}

def include_loader_project(value,schema,*,maximum=1000):
    from .event_payload_projection import project_schema
    if value is None:return None
    if isinstance(value,dict):return project_schema(value,schema)
    if not isinstance(value,(list,tuple)) or len(value)>maximum:raise ValueError("Relationship budget exceeded")
    return [project_schema(r,schema) for r in value]

def include_loader_execute(resource,value,loaders,fields,*,actor,authorize,maximum=1000):
    from .orm_tools import sync_call
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid budget")
    paths=include_loader_authorize(value,loaders,actor=actor,authorize=authorize)
    schemas=include_loader_fields(fields,paths);result={};remaining=maximum
    for path in paths:
        if remaining<1:raise ValueError("Relationship budget exceeded")
        projected=include_loader_project(sync_call(loaders[path],resource),schemas[path],maximum=remaining)
        remaining-=len(projected) if isinstance(projected,list) else 1
        result[path]=projected
    return result

def include_loader_response(resource,value,loaders,fields,**options):
    return {"includes":include_loader_execute(resource,value,loaders,fields,**options)}

def include_loader_report(value,loaders,fields):
    paths=include_loader_paths(value,loaders);schemas=include_loader_fields(fields,paths)
    return {"paths":paths,"fields":{k:v["fields"] for k,v in schemas.items()}}

def include_loader_service(loaders,fields,authorize):
    loaders=include_loader_contract(loaders)
    include_loader_fields(fields,loaders)
    return lambda resource,value,actor:include_loader_execute(resource,value,loaders,fields,actor=actor,authorize=authorize)

def include_loader_cost(value,loaders,weights,*,maximum):
    paths=include_loader_paths(value,loaders)
    if type(maximum) is not int or maximum<0 or not isinstance(weights,dict) or not set(paths)<=weights.keys() or any(type(v) is not int or v<1 for v in weights.values()):raise ValueError("Invalid cost")
    cost=sum(weights[k] for k in paths)
    if cost>maximum:raise ValueError("Include cost exceeded")
    return cost
