def apply_filters(statement, columns, filters):
    from itertools import islice
    rows=tuple(islice(filters,51))
    if len(rows)>50: raise ValueError("Too many filters")
    for field,operator,value in rows:
        if field not in columns: raise ValueError("Unknown field")
        c=columns[field]
        if operator=="eq": expr=c==value
        elif operator=="ne": expr=c!=value
        elif operator=="null_safe_eq": expr=c.is_not_distinct_from(value)
        elif operator=="null_safe_ne": expr=c.is_distinct_from(value)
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
    return ('eq','ne','gt','lt','gte','lte','is_null','in','not_in','null_safe_eq','null_safe_ne')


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

def filter_policy(columns,operators):
    if not isinstance(operators,dict) or any(k not in columns or not isinstance(v,(list,tuple,set,frozenset)) or not v or any(op not in filter_operators() for op in v) for k,v in operators.items()): raise ValueError("Invalid filter policy")
    return {k:tuple(dict.fromkeys(v)) for k,v in operators.items()}

def filter_policy_intersection(columns,left,right):
    a,b=filter_policy(columns,left),filter_policy(columns,right)
    return {k:tuple(v for v in ops if v in b.get(k,())) for k,ops in a.items() if any(v in b.get(k,()) for v in ops)}

def filter_fields(columns,filters):
    return tuple(dict.fromkeys(k for k,_,_ in filter_inventory(columns,filters)))

def filter_documents(columns,filters):
    return tuple({"field":k,"operator":op,"value":v} for k,op,v in filter_inventory(columns,filters))

def filter_exclude_fields(columns,filters,excluded):
    if not isinstance(excluded,(list,tuple,set,frozenset)) or any(k not in columns for k in excluded): raise ValueError("Invalid excluded fields")
    return tuple(row for row in filter_inventory(columns,filters) if row[0] not in excluded)

def filter_between(statement,columns,field,lower,upper):
    if lower is None or upper is None or lower>upper: raise ValueError("Invalid interval")
    return apply_filters(statement,columns,[(field,"gte",lower),(field,"lte",upper)])

def filter_not_between(statement,columns,field,lower,upper):
    if lower is None or upper is None or lower>upper: raise ValueError("Invalid interval")
    return apply_any_filters(statement,columns,[(field,"lt",lower),(field,"gt",upper)])

def filter_literal_contains(statement,columns,field,value,*,maximum=256):
    if field not in columns or not isinstance(value,str) or not value or type(maximum) is not int or not 1<=maximum<=4096 or len(value)>maximum: raise ValueError("Invalid text filter")
    return statement.where(columns[field].contains(value,autoescape=True))

def filter_require_fields(columns,filters,required):
    rows=filter_inventory(columns,filters)
    if not isinstance(required,(list,tuple,set,frozenset)) or not set(required)<=set(filter_fields(columns,rows)): raise ValueError("Missing required filter")
    return rows

def filter_compile(columns,filters,policy):
    from copy import deepcopy
    columns=dict(columns)
    rows=filter_allowed_operators(columns,filters,filter_policy(columns,policy))
    rows=tuple((field,op,deepcopy(value)) for field,op,value in rows)
    return lambda statement:apply_filters(statement,columns,rows)
