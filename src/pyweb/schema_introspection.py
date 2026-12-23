from sqlalchemy import inspect
def table_names(bind,schema=None):return sorted(inspect(bind).get_table_names(schema=schema))
def view_names(bind,schema=None):return sorted(inspect(bind).get_view_names(schema=schema))
def table_exists(bind,name,schema=None):return name in table_names(bind,schema)
def view_exists(bind,name,schema=None):return name in view_names(bind,schema)
def columns(bind,name,schema=None):return inspect(bind).get_columns(name,schema=schema)
def column_names(bind,name,schema=None):return [c["name"] for c in columns(bind,name,schema)]
def column_exists(bind,name,column,schema=None):return column in column_names(bind,name,schema)
def primary_key(bind,name,schema=None):return inspect(bind).get_pk_constraint(name,schema=schema)["constrained_columns"]
def foreign_keys(bind,name,schema=None):return inspect(bind).get_foreign_keys(name,schema=schema)
def unique_constraints(bind,name,schema=None):return inspect(bind).get_unique_constraints(name,schema=schema)
def indexes(bind,name,schema=None):return inspect(bind).get_indexes(name,schema=schema)
def schema_snapshot(bind,schema=None):
    return {name:{"columns":column_names(bind,name,schema),"primary_key":primary_key(bind,name,schema),"foreign_keys":foreign_keys(bind,name,schema),"unique_constraints":unique_constraints(bind,name,schema),"indexes":indexes(bind,name,schema)} for name in table_names(bind,schema)}

def column_details(bind,name,column,schema=None):
    for item in columns(bind,name,schema):
        if item["name"]==column:return item
    raise KeyError(column)

def nullable_columns(bind,name,schema=None):
    return tuple(c["name"] for c in columns(bind,name,schema) if c["nullable"])

def required_columns(bind,name,schema=None):
    pk=set(primary_key(bind,name,schema))
    return tuple(c["name"] for c in columns(bind,name,schema) if not c["nullable"] and c["default"] is None and c["name"] not in pk)

def column_defaults(bind,name,schema=None):
    return {c["name"]:c["default"] for c in columns(bind,name,schema) if c["default"] is not None}

def column_types(bind,name,schema=None):
    return {c["name"]:str(c["type"]) for c in columns(bind,name,schema)}

def indexed_columns(bind,name,schema=None):
    return tuple(dict.fromkeys(c for idx in indexes(bind,name,schema) for c in idx.get("column_names",[]) if c is not None))

def unique_column_groups(bind,name,schema=None):
    groups=[tuple(x["column_names"]) for x in unique_constraints(bind,name,schema)]
    return tuple(dict.fromkeys(groups))

def referenced_tables(bind,name,schema=None):
    return tuple(sorted({fk["referred_table"] for fk in foreign_keys(bind,name,schema)}))

def referencing_tables(bind,name,schema=None):
    return tuple(table for table in table_names(bind,schema) if name in referenced_tables(bind,table,schema))

def missing_columns(bind,name,expected,schema=None):
    actual=set(column_names(bind,name,schema))
    return tuple(c for c in dict.fromkeys(expected) if c not in actual)

def check_constraints(bind,name,schema=None):
    return inspect(bind).get_check_constraints(name,schema=schema)

def index_names(bind,name,schema=None):
    return tuple(sorted(i['name'] for i in indexes(bind,name,schema) if i.get('name')))

def has_index(bind,name,index,schema=None):
    return index in index_names(bind,name,schema)

def column_count(bind,name,schema=None):
    return len(columns(bind,name,schema))

def table_count(bind,schema=None):
    return len(table_names(bind,schema))

def nonnullable_columns(bind,name,schema=None):
    return tuple(c['name'] for c in columns(bind,name,schema) if not c['nullable'])

def foreign_key_columns(bind,name,schema=None):
    return tuple(dict.fromkeys(c for key in foreign_keys(bind,name,schema) for c in key['constrained_columns']))

def has_primary_key(bind,name,schema=None):
    return bool(primary_key(bind,name,schema))

def defaulted_columns(bind,name,schema=None):
    return tuple(c['name'] for c in columns(bind,name,schema) if c.get('default') is not None)

def column_type(bind,name,column,schema=None):
    return str(column_details(bind,name,column,schema)['type'])

def table_column_contract(bind,name,schema=None):
    return {c["name"]:{"type":str(c["type"]),"nullable":c["nullable"],"default":c.get("default")} for c in columns(bind,name,schema)}

def schema_column_contracts(bind,schema=None):
    return {name:table_column_contract(bind,name,schema) for name in table_names(bind,schema)}

def column_contract_diff(before,after):
    a,b=set(before),set(after)
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b)),"changed":tuple(sorted(k for k in a&b if before[k]!=after[k]))}

def schema_contract_diff(before,after):
    result=column_contract_diff(before,after)
    return {**result,"tables":{k:column_contract_diff(before[k],after[k]) for k in result["changed"]}}

def schema_missing_tables(bind,expected,schema=None):
    actual=set(table_names(bind,schema))
    return tuple(k for k in dict.fromkeys(expected) if k not in actual)

def schema_require_tables(bind,expected,schema=None):
    missing=schema_missing_tables(bind,expected,schema)
    if missing: raise ValueError("Missing tables: "+", ".join(missing))
    return True

def schema_dependency_map(bind,schema=None):
    return {name:referenced_tables(bind,name,schema) for name in table_names(bind,schema)}

def schema_unindexed_foreign_keys(bind,name,schema=None):
    groups=[tuple(primary_key(bind,name,schema))]+list(unique_column_groups(bind,name,schema))+[tuple(i.get("column_names",())) for i in indexes(bind,name,schema)]
    return tuple(tuple(k["constrained_columns"]) for k in foreign_keys(bind,name,schema) if not any(g[:len(k["constrained_columns"])]==tuple(k["constrained_columns"]) for g in groups))

def schema_require_columns(bind,name,expected,schema=None):
    missing=missing_columns(bind,name,expected,schema)
    if missing: raise ValueError("Missing columns: "+", ".join(missing))
    return True

def schema_table_statistics(bind,schema=None):
    return {name:{"columns":column_count(bind,name,schema),"indexes":len(indexes(bind,name,schema)),"foreign_keys":len(foreign_keys(bind,name,schema))} for name in table_names(bind,schema)}