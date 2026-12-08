def ordered_providers(providers):
    items=tuple(providers)
    by_type={type(p):p for p in items}
    if len(items)!=len(by_type):raise ValueError("Duplicate provider type")
    active=set()
    done=set()
    result=[]
    def visit(kind):
        if kind in done:return
        if kind in active:raise ValueError("Provider dependency cycle")
        if kind not in by_type:raise ValueError("Missing provider dependency")
        active.add(kind)
        provider=by_type[kind]
        for dependency in getattr(provider,"requires",()):visit(dependency)
        active.remove(kind)
        done.add(kind)
        result.append(provider)
    for kind in by_type:visit(kind)
    return tuple(result)
