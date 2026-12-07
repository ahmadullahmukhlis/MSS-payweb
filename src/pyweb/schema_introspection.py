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
