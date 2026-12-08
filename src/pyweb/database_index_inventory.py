from sqlalchemy import inspect

def index_inventory(db,table,*,schema=None):
    if not isinstance(table,str) or not table:raise ValueError("Table required")
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    indexes=inspector.get_indexes(table,schema=schema)
    return [{"name":row["name"],"columns":list(row.get("column_names",[])),"unique":bool(row.get("unique"))} for row in sorted(indexes,key=lambda row:row["name"])]
