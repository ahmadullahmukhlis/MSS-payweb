from sqlalchemy import or_
def literal_search(statement,columns,term,*,case_sensitive=False):
    from itertools import islice
    columns=tuple(islice(columns,21))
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
    if not 1<=len(rows)<=20 or len(set(rows))!=len(rows) or not set(rows)<=set(columns.keys()): raise ValueError('Invalid search fields')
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
    from itertools import islice
    rows=tuple(islice(columns,21))
    for term in search_terms(value): statement=statement.where(search_expression(rows,term,**options))
    return statement


def search_any_terms(statement,columns,value,**options):
    from itertools import islice
    rows=tuple(islice(columns,21))
    return statement.where(or_(*(search_expression(rows,term,**options) for term in search_terms(value))))


def search_exclude(statement,columns,term,**options):
    from sqlalchemy import not_
    return statement.where(not_(search_expression(columns,term,**options)))


def search_policy_query(statement,columns,fields,term,*,allowed,**options):
    if not isinstance(fields,(list,tuple)) or not isinstance(allowed,(tuple,list,set,frozenset)) or not set(fields)<=set(allowed): raise PermissionError('Search fields denied')
    return search_fields_query(statement,columns,fields,term,**options)

def search_model_columns(model,fields):
    from sqlalchemy import inspect
    hidden=set(getattr(model,"__hidden__",()))|{"password_hash","digest","secret"}
    mapped=set(inspect(model).column_attrs.keys())-hidden
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=20 or len(set(fields))!=len(fields) or not set(fields)<=mapped:raise ValueError("Invalid mapped fields")
    from sqlalchemy import String
    if any(not isinstance(inspect(model).column_attrs[k].columns[0].type,String) for k in fields):raise ValueError("Text field required")
    return {k:getattr(model,k) for k in fields}

def search_model_filter(query,fields,term,**options):
    columns=search_model_columns(query.model,fields)
    return search_fields_query(query._select(),columns,fields,term,**options)

def search_clause_policy(clauses):
    if not isinstance(clauses,(tuple,list)) or not 1<=len(clauses)<=20:raise ValueError("Invalid clauses")
    result=[]
    for row in clauses:
        if not isinstance(row,dict) or set(row)!={"fields","term","mode","case_sensitive"} or type(row["case_sensitive"]) is not bool:raise ValueError("Invalid clause")
        search_pattern(row["term"],mode=row["mode"])
        result.append(dict(row))
    return tuple(result)

def search_clause_expression(columns,clauses,*,match_all=True):
    from sqlalchemy import and_
    if type(match_all) is not bool:raise ValueError("Invalid match policy")
    expressions=[]
    for row in search_clause_policy(clauses):
        expressions.append(search_expression(search_columns(columns,row["fields"]),row["term"],mode=row["mode"],case_sensitive=row["case_sensitive"]))
    return (and_ if match_all else or_)(*expressions)

def search_clause_query(statement,columns,clauses,**options):
    return statement.where(search_clause_expression(columns,clauses,**options))

def search_clause_fields(clauses):
    rows=search_clause_policy(clauses)
    if any(not isinstance(r["fields"],(list,tuple)) or not 1<=len(r["fields"])<=20 or any(not isinstance(k,str) for k in r["fields"]) for r in rows):raise ValueError("Invalid fields")
    return tuple(dict.fromkeys(k for r in rows for k in r["fields"]))

def search_model_clauses(query,clauses,**options):
    fields=search_clause_fields(clauses)
    return search_clause_query(query._select(),search_model_columns(query.model,list(fields)),clauses,**options)

def search_clause_authorized(query,clauses,*,actor,authorize,**options):
    from .orm_tools import sync_call
    from copy import deepcopy
    clauses=deepcopy(clauses)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in search_clause_fields(clauses)):raise PermissionError("Search field denied")
    return search_model_clauses(query,clauses,**options)

def search_clause_report(clauses):
    rows=search_clause_policy(clauses)
    return {"clauses":len(rows),"fields":search_clause_fields(rows),"modes":tuple(r["mode"] for r in rows)}

def search_clause_require_budget(clauses,maximum):
    if type(maximum) is not int or maximum<1:raise ValueError("Invalid budget")
    rows=search_clause_policy(clauses)
    if sum(len(r["term"].encode()) for r in rows)>maximum:raise ValueError("Search budget exceeded")
    return rows
