from sqlalchemy import inspect

def index_inventory(db,table,*,schema=None):
    if not isinstance(table,str) or not table:raise ValueError("Table required")
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    indexes=inspector.get_indexes(table,schema=schema)
    return [{"name":row["name"],"columns":list(row.get("column_names",[])),"unique":bool(row.get("unique"))} for row in sorted(indexes,key=lambda row:row["name"])]

def index_names(rows):
    return tuple(row["name"] for row in rows)

def unique_indexes(rows):
    return tuple(row for row in rows if row["unique"] is True)

def indexes_for_column(rows,column):
    return tuple(row["name"] for row in rows if column in row["columns"])

def leading_indexes(rows,columns):
    columns=tuple(columns)
    if not columns:raise ValueError("Expected columns")
    return tuple(row["name"] for row in rows if tuple(row["columns"][:len(columns)])==columns)

def exact_indexes(rows,columns,*,unique=None):
    columns=tuple(columns)
    if not columns or (unique is not None and type(unique) is not bool):raise ValueError("Invalid index selection")
    return tuple(row["name"] for row in rows if tuple(row["columns"])==columns and (unique is None or row["unique"] is unique))

def unindexed_columns(rows,columns):
    covered={col for row in rows for col in row["columns"]}
    return tuple(dict.fromkeys(col for col in columns if col not in covered))

def duplicate_index_groups(rows):
    groups={}
    for row in rows:
        if None in row["columns"]:continue
        groups.setdefault((tuple(row["columns"]),row["unique"]),[]).append(row["name"])
    return tuple(tuple(sorted(names)) for names in groups.values() if len(names)>1)

def index_report(db,table,*,schema=None):
    rows=index_inventory(db,table,schema=schema)
    return {"indexes":rows,"count":len(rows),"unique_count":len(unique_indexes(rows)),"duplicate_column_groups":duplicate_index_groups(rows)}

def missing_index_names(rows,required):
    return tuple(sorted(set(required)-set(index_names(rows))))

def require_index_prefix(db,table,columns,*,schema=None):
    found=leading_indexes(index_inventory(db,table,schema=schema),columns)
    if not found:raise ValueError("Required index prefix missing")
    return found
