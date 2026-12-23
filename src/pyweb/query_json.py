from sqlalchemy import inspect, JSON, and_, or_
def _attr(query,name):
    if name not in inspect(query.model).column_attrs:raise ValueError("Unknown column")
    attr=getattr(query.model,name)
    if not isinstance(attr.type,JSON):raise TypeError("Expected JSON column")
    return attr
def _path(query,name,path):
    if not isinstance(path,(tuple,list)) or not path or len(path)>16 or any(type(k) not in (str,int) or isinstance(k,int) and k<0 for k in path):raise ValueError("Invalid JSON path")
    return _attr(query,name)[tuple(path)]
def json_string(query,name,path,value):
    if not isinstance(value,str):raise TypeError("Expected string")
    return query.filter(_path(query,name,path).as_string()==value)
def json_integer(query,name,path,value):
    if type(value) is not int:raise TypeError("Expected integer")
    return query.filter(_path(query,name,path).as_integer()==value)
def json_boolean(query,name,path,value):
    if type(value) is not bool:raise TypeError("Expected boolean")
    return query.filter(_path(query,name,path).as_boolean()==value)
def json_number(query,name,path,value):
    if type(value) not in (int,float):raise TypeError("Expected number")
    return query.filter(_path(query,name,path).as_float()==value)
def json_string_in(query,name,path,values):
    if any(not isinstance(v,str) for v in values):raise TypeError("Expected strings")
    return query.filter(_path(query,name,path).as_string().in_(values))
def json_integer_between(query,name,path,lower,upper):
    if type(lower) is not int or type(upper) is not int or lower>upper:raise ValueError("Invalid bounds")
    return query.filter(_path(query,name,path).as_integer().between(lower,upper))
def json_string_like(query,name,path,pattern):
    return query.filter(_path(query,name,path).as_string().like(pattern))
def json_order_string(query,name,path,descending=False):
    expr=_path(query,name,path).as_string()
    return query._new(query.statement.order_by(expr.desc() if descending else expr.asc()))
def json_order_integer(query,name,path,descending=False):
    expr=_path(query,name,path).as_integer()
    return query._new(query.statement.order_by(expr.desc() if descending else expr.asc()))
def json_pluck_string(query,name,path):
    return list(query.session.scalars(query._select().with_only_columns(_path(query,name,path).as_string())))
def json_pluck_integer(query,name,path):
    return list(query.session.scalars(query._select().with_only_columns(_path(query,name,path).as_integer())))
def json_sql_null(query,name):
    return query.filter(_attr(query,name).is_(None))


def _finite_number(value):
    import math
    if type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)):
        raise ValueError("Expected finite number")
    return value


def json_integer_gt(query, name, path, value):
    if type(value) is not int:
        raise TypeError("Expected integer")
    return query.filter(_path(query, name, path).as_integer() > value)


def json_integer_lt(query, name, path, value):
    if type(value) is not int:
        raise TypeError("Expected integer")
    return query.filter(_path(query, name, path).as_integer() < value)


def json_number_between(query, name, path, lower, upper):
    lower, upper = _finite_number(lower), _finite_number(upper)
    if lower > upper:
        raise ValueError("Invalid bounds")
    return query.filter(_path(query, name, path).as_float().between(lower, upper))


def json_string_starts_with(query, name, path, value):
    if not isinstance(value, str):
        raise TypeError("Expected string")
    return query.filter(_path(query, name, path).as_string().startswith(value, autoescape=True))


def json_string_ends_with(query, name, path, value):
    if not isinstance(value, str):
        raise TypeError("Expected string")
    return query.filter(_path(query, name, path).as_string().endswith(value, autoescape=True))


def json_string_contains(query, name, path, value):
    if not isinstance(value, str):
        raise TypeError("Expected string")
    return query.filter(_path(query, name, path).as_string().contains(value, autoescape=True))


def json_integer_in(query, name, path, values):
    from itertools import islice
    items = tuple(islice(values, 1001))
    if len(items) > 1000 or any(type(value) is not int for value in items):
        raise ValueError("Invalid integer selection")
    return query.filter(_path(query, name, path).as_integer().in_(items))


def json_order_number(query, name, path, *, descending=False):
    if type(descending) is not bool:
        raise TypeError("Expected boolean direction")
    expression = _path(query, name, path).as_float()
    return query._new(query.statement.order_by(expression.desc() if descending else expression.asc()))


def json_pluck_number(query, name, path):
    return list(query.session.scalars(query._select().with_only_columns(_path(query, name, path).as_float())))


def json_pluck_boolean(query, name, path):
    return list(query.session.scalars(query._select().with_only_columns(_path(query, name, path).as_boolean())))

def json_integer_gte(query,name,path,value):
    if type(value) is not int:raise TypeError('Expected integer')
    return query.filter(_path(query,name,path).as_integer()>=value)

def json_integer_lte(query,name,path,value):
    if type(value) is not int:raise TypeError('Expected integer')
    return query.filter(_path(query,name,path).as_integer()<=value)

def json_number_gt(query,name,path,value):
    return query.filter(_path(query,name,path).as_float()>_finite_number(value))

def json_number_lt(query,name,path,value):
    return query.filter(_path(query,name,path).as_float()<_finite_number(value))

def json_string_not_equal(query,name,path,value):
    if not isinstance(value,str):raise TypeError('Expected string')
    return query.filter(_path(query,name,path).as_string()!=value)

def json_integer_not_in(query,name,path,values):
    from itertools import islice
    items=tuple(islice(values,1001))
    if len(items)>1000 or any(type(v) is not int for v in items):raise ValueError('Invalid integer selection')
    return query.filter(_path(query,name,path).as_integer().not_in(items))

def json_boolean_not_equal(query,name,path,value):
    if type(value) is not bool:raise TypeError('Expected boolean')
    return query.filter(_path(query,name,path).as_boolean()!=value)

def json_string_null(query,name,path):
    return query.filter(_path(query,name,path).as_string().is_(None))

def json_string_not_null(query,name,path):
    return query.filter(_path(query,name,path).as_string().is_not(None))

def json_typed_expression(query,name,path,kind):
    expression=_path(query,name,path)
    if kind not in ('string','integer','boolean','number'):raise ValueError('Invalid JSON scalar type')
    return getattr(expression,{'string':'as_string','integer':'as_integer','boolean':'as_boolean','number':'as_float'}[kind])()
