def permissive_actions(components):
    result=[]
    for name,(_,_,actions) in components.components.items():
        for action,(schema,_) in actions.items():
            if schema.model_config.get("extra")!="forbid":result.append((name,action))
    return sorted(result)
def require_strict_schemas(components):
    if permissive_actions(components):raise RuntimeError("Reactive action schemas must forbid extra fields")
