from sqlalchemy import or_
def literal_search(statement,columns,term,*,case_sensitive=False):
    columns=tuple(columns)
    if not columns or len(columns)>20 or not isinstance(term,str) or not term or len(term)>256 or type(case_sensitive) is not bool:
        raise ValueError("Invalid search")
    escaped=term.replace("!","!!").replace("%","!%").replace("_","!_")
    pattern="%"+escaped+"%"
    return statement.where(or_(*(c.like(pattern,escape="!") if case_sensitive else c.ilike(pattern,escape="!") for c in columns)))


def escape_search_term(term):
    if not isinstance(term,str) or not 1<=len(term)<=256: raise ValueError('Invalid term')
    return term.replace('!','!!').replace('%','!%').replace('_','!_')


def search_pattern(term,*,mode='contains'):
    v=escape_search_term(term)
    if mode not in ('contains','prefix','suffix','exact'): raise ValueError('Invalid search mode')
    return ('%' if mode in ('contains','suffix') else '')+v+('%' if mode in ('contains','prefix') else '')


def search_columns(columns,fields):
    from itertools import islice
    if isinstance(fields,(str,bytes)): raise ValueError('Expected field collection')
    rows=tuple(islice(fields,21))
    if not 1<=len(rows)<=20 or len(set(rows))!=len(rows) or not set(rows)<=columns.keys(): raise ValueError('Invalid search fields')
    return tuple(columns[k] for k in rows)


def search_expression(columns,term,*,mode='contains',case_sensitive=False):
    from itertools import islice
    rows=tuple(islice(columns,21));pattern=search_pattern(term,mode=mode)
    if not 1<=len(rows)<=20 or type(case_sensitive) is not bool: raise ValueError('Invalid search')
    return or_(*(c.like(pattern,escape='!') if case_sensitive else c.ilike(pattern,escape='!') for c in rows))


def search_fields_query(statement,columns,fields,term,**options):
    return statement.where(search_expression(search_columns(columns,fields),term,**options))


def search_terms(value,*,maximum=10):
    if not isinstance(value,str) or len(value)>1024 or type(maximum) is not int or not 1<=maximum<=20: raise ValueError('Invalid search')
    rows=tuple(dict.fromkeys(value.split()))
    if not rows or len(rows)>maximum or any(len(v)>256 for v in rows): raise ValueError('Invalid terms')
    return rows


def search_all_terms(statement,columns,value,**options):
    rows=tuple(columns)
    for term in search_terms(value): statement=statement.where(search_expression(rows,term,**options))
    return statement


def search_any_terms(statement,columns,value,**options):
    rows=tuple(columns)
    return statement.where(or_(*(search_expression(rows,term,**options) for term in search_terms(value))))


def search_exclude(statement,columns,term,**options):
    from sqlalchemy import not_
    return statement.where(not_(search_expression(columns,term,**options)))


def search_policy_query(statement,columns,fields,term,*,allowed,**options):
    if not isinstance(fields,(list,tuple)) or not isinstance(allowed,(tuple,list,set,frozenset)) or not set(fields)<=set(allowed): raise PermissionError('Search fields denied')
    return search_fields_query(statement,columns,fields,term,**options)
