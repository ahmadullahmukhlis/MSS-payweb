from sqlalchemy import inspect

def scalar_subquery(query,field):
    if field not in inspect(query.model).column_attrs:raise ValueError("Unknown mapped field")
    return query._select().with_only_columns(getattr(query.model,field),maintain_column_froms=True).scalar_subquery()
