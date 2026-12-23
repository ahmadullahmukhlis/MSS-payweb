from dataclasses import dataclass
@dataclass(frozen=True)
class SortField:
    name:str
    descending:bool=False

def parse_sort(value, allowed, *, maximum=10, default=''):
    if not isinstance(value,str) or type(maximum) is not int or maximum<1: raise ValueError("Invalid sort")
    if not isinstance(default,str):raise ValueError("Invalid default sort")
    if not value.strip():value=default
    if len(value)>8192:raise ValueError("Sort exceeds budget")
    if not value.strip(): return ()
    tokens=value.split(",",maximum)
    if len(tokens)>maximum: raise ValueError("Too many sort fields")
    result=[]
    seen=set()
    for token in tokens:
        token=token.strip()
        desc=token.startswith("-")
        name=token[1:] if desc else token
        if not name or name not in allowed or name in seen: raise ValueError("Invalid sort field")
        seen.add(name)
        result.append(SortField(name,desc))
    return tuple(result)

def format_sort(fields, allowed):
    from itertools import islice
    fields = tuple(islice(fields, 101))
    if len(fields) > 100 or any(not isinstance(f, SortField) or type(f.descending) is not bool or not isinstance(f.name,str) or f.name.startswith("-") or "," in f.name or f.name != f.name.strip() for f in fields):
        raise ValueError("Invalid sort fields")
    value = ",".join(("-" if f.descending else "") + f.name for f in fields)
    parse_sort(value, allowed, maximum=100)
    return value

def sort_reverse(value, allowed):
    return format_sort((SortField(f.name, not f.descending) for f in parse_sort(value, allowed)), allowed)

def sort_append(value, additional, allowed):
    fields = list(parse_sort(value, allowed))
    for f in parse_sort(additional, allowed):
        if f.name not in {x.name for x in fields}:
            fields.append(f)
    return format_sort(fields, allowed)

def sort_remove(value, names, allowed):
    if isinstance(names, (str, bytes)):
        raise ValueError("Expected field names")
    excluded = set(names)
    if not excluded <= set(allowed):
        raise ValueError("Unknown sort field")
    return format_sort((f for f in parse_sort(value, allowed) if f.name not in excluded), allowed)

def sort_direction(value, name, allowed):
    return next(("desc" if f.descending else "asc" for f in parse_sort(value, allowed) if f.name == name), None)

def sort_toggle(value, name, allowed):
    if name not in allowed:
        raise ValueError("Unknown sort field")
    fields = list(parse_sort(value, allowed))
    if name not in {f.name for f in fields}:
        fields.append(SortField(name))
    else:
        fields = [SortField(f.name, not f.descending) if f.name == name else f for f in fields]
    return format_sort(fields, allowed)

def sort_require_tiebreaker(value, name, allowed):
    if name not in allowed:
        raise ValueError("Unknown tie-breaker")
    return sort_append(value, name, allowed)

def sort_records(records, value, allowed, *, maximum=10000):
    from itertools import islice
    from collections.abc import Mapping
    if type(maximum) is not int or not 1 <= maximum <= 100000:
        raise ValueError("Invalid row budget")
    fields = parse_sort(value, allowed)
    result = list(islice(records, maximum + 1))
    if len(result) > maximum or any(not isinstance(row, Mapping) or any(f.name not in row for f in fields) for row in result):
        raise ValueError("Invalid sortable rows")
    for f in reversed(fields):
        result.sort(key=lambda row: row[f.name], reverse=f.descending)
    return result

def sort_projection(value, allowed):
    return tuple(f.name for f in parse_sort(value, allowed))

def sort_schema_report(value, allowed):
    return tuple({"field": f.name, "direction": "desc" if f.descending else "asc", "priority": i} for i, f in enumerate(parse_sort(value, allowed), 1))


def sort_prepend(value, additional, allowed):
    first = parse_sort(additional, allowed)
    names = {field.name for field in first}
    return format_sort((*first, *(field for field in parse_sort(value, allowed) if field.name not in names)), allowed)


def sort_set_direction(value, name, allowed, *, descending):
    if name not in allowed or type(descending) is not bool:
        raise ValueError("Invalid sort field or direction")
    fields = list(parse_sort(value, allowed))
    if any(f.name == name for f in fields):
        fields = [SortField(f.name, descending) if f.name == name else f for f in fields]
    else:
        fields.append(SortField(name, descending))
    return format_sort(fields, allowed)


def sort_move(value, name, position, allowed):
    fields = list(parse_sort(value, allowed))
    if type(position) is not int or not 0 <= position < len(fields):
        raise ValueError("Invalid sort position")
    field = next((f for f in fields if f.name == name), None)
    if field is None:
        raise KeyError(name)
    fields.remove(field)
    fields.insert(position, field)
    return format_sort(fields, allowed)


def sort_is_prefix(value, prefix, allowed):
    fields, leading = parse_sort(value, allowed), parse_sort(prefix, allowed)
    return fields[:len(leading)] == leading


def sort_require_fields(value, required, allowed):
    fields = parse_sort(value, allowed)
    names = {f.name for f in fields}
    if not set(required) <= names:
        raise ValueError("Required sort fields missing")
    return fields


def sort_conflicts(left, right, allowed):
    a = {f.name:f.descending for f in parse_sort(left, allowed)}
    b = {f.name:f.descending for f in parse_sort(right, allowed)}
    return tuple(k for k in a if k in b and a[k] != b[k])


def sort_sql_order(value, columns):
    """Build order expressions from trusted, explicitly mapped SQLAlchemy columns."""
    from collections.abc import Mapping
    from sqlalchemy.sql.elements import ColumnElement
    if not isinstance(columns, Mapping) or any(not isinstance(c, ColumnElement) for c in columns.values()):
        raise TypeError("Expected SQL column mapping")
    return tuple(columns[f.name].desc() if f.descending else columns[f.name].asc() for f in parse_sort(value, columns))


def sort_apply_statement(statement, value, columns, *, replace=False):
    if type(replace) is not bool:
        raise TypeError("Expected boolean replacement policy")
    ordering = sort_sql_order(value, columns)
    if replace:
        statement = statement.order_by(None)
    return statement.order_by(*ordering)


def sort_records_nulls_last(records, value, allowed, *, maximum=10000):
    from itertools import islice
    from collections.abc import Mapping
    if type(maximum) is not int or not 1 <= maximum <= 100000:
        raise ValueError("Invalid row budget")
    fields = parse_sort(value, allowed)
    result = list(islice(records, maximum + 1))
    if len(result) > maximum or any(not isinstance(r, Mapping) or any(f.name not in r for f in fields) for r in result):
        raise ValueError("Invalid sortable rows")
    for f in reversed(fields):
        present = [r for r in result if r[f.name] is not None]
        missing = [r for r in result if r[f.name] is None]
        present.sort(key=lambda r: r[f.name], reverse=f.descending)
        result = present + missing
    return result


def sort_equivalent(left, right, allowed):
    return parse_sort(left, allowed) == parse_sort(right, allowed)
