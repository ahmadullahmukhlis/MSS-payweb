def apply_filters(statement, columns, filters):
    from itertools import islice
    rows=tuple(islice(filters,51))
    if len(rows)>50: raise ValueError("Too many filters")
    for field,operator,value in rows:
        if field not in columns: raise ValueError("Unknown field")
        c=columns[field]
        if operator=="eq": expr=c==value
        elif operator=="ne": expr=c!=value
        elif operator=="gt": expr=c>value
        elif operator=="lt": expr=c<value
        elif operator=="gte": expr=c>=value
        elif operator=="lte": expr=c<=value
        elif operator=="is_null":
            if type(value) is not bool:raise ValueError("Expected boolean null filter")
            expr=c.is_(None) if value else c.is_not(None)
        elif operator=="not_in":
            if not isinstance(value,(tuple,list)) or len(value)>1000 or any(item is None for item in value):raise ValueError("Invalid NOT IN values")
            expr=c.not_in(value)
        elif operator=="in":
            if not isinstance(value,(tuple,list)) or len(value)>1000: raise ValueError("Invalid IN values")
            expr=c.in_(value)
        else: raise ValueError("Unknown operator")
        statement=statement.where(expr)
    return statement


def filter_operators():
    return ('eq','ne','gt','lt','gte','lte','is_null','in','not_in')


def filter_inventory(columns,filters,*,maximum=50):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=50: raise ValueError('Invalid filter budget')
    rows=tuple(islice(filters,maximum+1))
    if len(rows)>maximum: raise ValueError('Filter budget exceeded')
    for field,op,value in rows:
        if field not in columns or op not in filter_operators(): raise ValueError('Unknown filter')
        if op=='is_null' and type(value) is not bool: raise ValueError('Expected boolean')
        if op in ('in','not_in') and (not isinstance(value,(list,tuple)) or len(value)>1000 or op=='not_in' and None in value): raise ValueError('Invalid membership')
    return rows


def filters_from_mapping(columns,values):
    if not isinstance(values,dict): raise TypeError('Expected mapping')
    return filter_inventory(columns,((k,'is_null' if v is None else 'eq',True if v is None else v) for k,v in values.items()))


def filter_document(columns,rows):
    if not isinstance(rows,(tuple,list)) or len(rows)>50 or any(not isinstance(v,dict) or set(v)!={'field','operator','value'} for v in rows): raise ValueError('Invalid filter document')
    return filter_inventory(columns,((r['field'],r['operator'],r['value']) for r in rows))


def filter_document_query(statement,columns,rows):
    return apply_filters(statement,columns,filter_document(columns,rows))


def filter_expression(columns,field,operator,value):
    from sqlalchemy import select
    row=filter_inventory(columns,[(field,operator,value)])
    return apply_filters(select(1),columns,row).whereclause


def apply_any_filters(statement,columns,filters):
    from sqlalchemy import or_,false
    rows=filter_inventory(columns,filters)
    return statement.where(or_(*(filter_expression(columns,*r) for r in rows)) if rows else false())


def apply_filter_groups(statement,columns,groups):
    if not isinstance(groups,(list,tuple)) or not 1<=len(groups)<=20: raise ValueError('Invalid filter groups')
    for group in groups: statement=apply_any_filters(statement,columns,group)
    return statement


def filter_allowed_operators(columns,filters,policy):
    rows=filter_inventory(columns,filters)
    if not isinstance(policy,dict) or any(k not in policy or op not in policy[k] for k,op,_ in rows): raise PermissionError('Filter denied')
    return rows


def filter_query_policy(statement,columns,filters,policy):
    return apply_filters(statement,columns,filter_allowed_operators(columns,filters,policy))
