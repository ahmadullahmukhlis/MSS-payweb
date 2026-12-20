def compose(query,*transforms,observe=None):
    from .database import Query
    if not isinstance(query,Query):raise TypeError("Expected query")
    if len(transforms)>100 or any(not callable(t) for t in transforms) or (observe is not None and not callable(observe)):raise TypeError("Invalid query transforms")
    for index,transform in enumerate(transforms):
        result=transform(query)
        if not isinstance(result,Query) or result.model is not query.model or result.session is not query.session:raise ValueError("Transform changed query context")
        if observe is not None:observe(index,result)
        query=result
    return query
