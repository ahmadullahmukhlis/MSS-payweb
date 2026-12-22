"""Read-only database schema inspection with no row or credential output."""
import json
import sys
from sqlalchemy import inspect
from .cli_tables import show_records, clean_cell
from .cli_presentation import color_enabled, paint

def database_schema(engine,*,schema=None,table=None):
    inspector=inspect(engine)
    names=sorted(inspector.get_table_names(schema=schema))
    result={"dialect":engine.dialect.name,"schema":schema,"table_count":len(names)}
    if table is None:
        result["tables"]=names
        return result
    if table not in names:
        raise ValueError("Table not found in selected schema")
    result["table"]=table
    result["columns"]=[{"name":c["name"],"type":str(c["type"]),"nullable":bool(c["nullable"])} for c in inspector.get_columns(table,schema=schema)]
    result["primary_key"]=inspector.get_pk_constraint(table,schema=schema).get("constrained_columns") or []
    result["indexes"]=[{"name":i.get("name"),"columns":i.get("column_names") or [],"unique":bool(i.get("unique"))} for i in inspector.get_indexes(table,schema=schema)]
    result["foreign_keys"]=[{"columns":f.get("constrained_columns") or [],"target_table":f.get("referred_table"),"target_schema":f.get("referred_schema"),"target_columns":f.get("referred_columns") or []} for f in inspector.get_foreign_keys(table,schema=schema)]
    return result

def show_schema(engine,*,schema=None,table=None,as_json=False,color_mode=None,stream=None):
    stream=sys.stdout if stream is None else stream
    data=database_schema(engine,schema=schema,table=table)
    if as_json:
        print(json.dumps(data,ensure_ascii=False),file=stream)
        return 0
    color=color_enabled(stream,color_mode)
    print(paint("MSS PayWeb · Database schema","1;32",color),file=stream)
    print("Dialect: "+clean_cell(data["dialect"]),file=stream)
    print("Schema: "+clean_cell(schema or "(default)"),file=stream)
    if table is None:
        show_records("Tables",("Table",),[{"Table":name} for name in data["tables"]],color_mode=color_mode,stream=stream)
    else:
        print("Table: "+clean_cell(table),file=stream)
        show_records("Columns",("Column","Type","Nullable"),[{"Column":c["name"],"Type":c["type"],"Nullable":c["nullable"]} for c in data["columns"]],color_mode=color_mode,stream=stream)
        print("Primary key: "+clean_cell(", ".join(data["primary_key"]) or "(none)"),file=stream)
        show_records("Indexes",("Index","Columns","Unique"),[{"Index":i["name"] or "(unnamed)","Columns":", ".join(str(c) for c in i["columns"]),"Unique":i["unique"]} for i in data["indexes"]],color_mode=color_mode,stream=stream)
        show_records("Foreign keys",("Columns","Target","Target columns"),[{"Columns":", ".join(f["columns"]),"Target":((f["target_schema"]+".") if f["target_schema"] else "")+str(f["target_table"]),"Target columns":", ".join(f["target_columns"])} for f in data["foreign_keys"]],color_mode=color_mode,stream=stream)
    return 0

def schema_table_selection(engine,*,schema=None,tables=None):
    available=database_schema(engine,schema=schema)["tables"]
    if tables is None:
        return tuple(sorted(available))
    if isinstance(tables,str):
        raise ValueError("table selection must be a sequence")
    names=tuple(dict.fromkeys(tables))
    if set(names)-set(available):
        raise ValueError("unknown table")
    return tuple(sorted(names))

def schema_metadata_snapshot(engine,*,schema=None,tables=None):
    names=schema_table_selection(engine,schema=schema,tables=tables)
    return {name:database_schema(engine,schema=schema,table=name) for name in names}

def schema_column_inventory(snapshot):
    return {name:tuple(sorted(column["name"] for column in info["columns"])) for name,info in snapshot.items()}

def schema_snapshot_digest(snapshot):
    import json,hashlib
    return hashlib.sha256(json.dumps(snapshot,sort_keys=True,default=str).encode()).hexdigest()

def schema_snapshot_changes(before,after):
    return {"added":tuple(sorted(set(after)-set(before))),"removed":tuple(sorted(set(before)-set(after))),"changed":tuple(sorted(name for name in set(before)&set(after) if before[name]!=after[name]))}

def schema_column_changes(before,after):
    old=schema_column_inventory(before)
    new=schema_column_inventory(after)
    return {name:{"added":tuple(sorted(set(new.get(name,()))-set(old.get(name,())))),"removed":tuple(sorted(set(old.get(name,()))-set(new.get(name,()))))} for name in sorted(set(old)|set(new)) if old.get(name)!=new.get(name)}

def schema_snapshot_summary(snapshot):
    return {"tables":len(snapshot),"columns":sum(len(info["columns"]) for info in snapshot.values()),"digest":schema_snapshot_digest(snapshot)}

def require_schema_snapshot(before,after):
    if any(schema_snapshot_changes(before,after).values()):
        raise ValueError("schema snapshot drift")
    return after

def schema_snapshot_json(snapshot):
    import json
    return json.dumps(snapshot,sort_keys=True,default=str)

def schema_snapshot_exit_code(before,after):
    return int(any(schema_snapshot_changes(before,after).values()))
