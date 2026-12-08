def compose(query,*transforms):
    from .database import Query
    for transform in transforms:
        if not callable(transform):raise TypeError("Expected query transform")
        result=transform(query)
        if not isinstance(result,Query) or result.model is not query.model or result.session is not query.session:raise ValueError("Transform changed query context")
        query=result
    return query
