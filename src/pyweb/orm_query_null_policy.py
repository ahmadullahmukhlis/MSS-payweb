def apply_null_filters(statement,columns,filters):
    from itertools import islice
    filters=tuple(islice(filters,51))
    if len(filters)>50: raise ValueError("Too many filters")
    seen=set()
    for name,is_null in filters:
        if name not in columns or type(is_null) is not bool or name in seen:
            raise ValueError("Invalid null filter")
        seen.add(name)
        column=columns[name]
        statement=statement.where(column.is_(None) if is_null else column.is_not(None))
    return statement

def null_field_selection(columns,fields):
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=50 or len(set(fields))!=len(fields) or not set(fields)<=columns.keys():raise ValueError("Invalid fields")
    return tuple(columns[k] for k in fields)

def null_any(statement,columns,fields):
    from sqlalchemy import or_
    return statement.where(or_(*(c.is_(None) for c in null_field_selection(columns,fields))))

def null_all(statement,columns,fields):
    return statement.where(*(c.is_(None) for c in null_field_selection(columns,fields)))

def nonnull_any(statement,columns,fields):
    from sqlalchemy import or_
    return statement.where(or_(*(c.is_not(None) for c in null_field_selection(columns,fields))))

def nonnull_all(statement,columns,fields):
    return statement.where(*(c.is_not(None) for c in null_field_selection(columns,fields)))

def null_safe_equals(column,value):
    return column.is_not_distinct_from(value)

def null_safe_not_equals(column,value):
    return column.is_distinct_from(value)

def null_sort(column,*,descending=False,nulls_first=False):
    if type(descending) is not bool or type(nulls_first) is not bool:raise ValueError("Invalid ordering")
    order=column.desc() if descending else column.asc()
    return order.nulls_first() if nulls_first else order.nulls_last()

def null_coalesce_column(column,default):
    from sqlalchemy import func
    if default is None:raise ValueError("Non-null default required")
    return func.coalesce(column,default)

def null_model_filters(query,filters):
    from sqlalchemy import inspect
    mapped=set(inspect(query.model).column_attrs.keys())-set(getattr(query.model,"__hidden__",()))-{"password_hash","digest","secret"}
    if not isinstance(filters,(list,tuple)) or len(filters)>50 or any(k not in mapped for k,_ in filters):raise ValueError("Invalid mapped filter")
    return apply_null_filters(query._select(),{k:getattr(query.model,k) for k in mapped},filters)
