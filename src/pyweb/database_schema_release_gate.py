"""Opt-in release gate for required database tables and primary keys."""
from dataclasses import dataclass
from .database_schema_required_tables import SchemaContract
from .database_schema_primary_key_contract import check_primary_keys

@dataclass(frozen=True)
class SchemaReport:
    tables: dict
    primary_keys: dict
    @property
    def ready(self):
        return not self.tables and not self.primary_keys
    def require(self):
        if not self.ready:
            raise RuntimeError("Schema release gate failed")

def schema_gate(db,*,tables,primary_keys,schema=None):
    if not isinstance(tables,dict) or not isinstance(primary_keys,dict) or not 1<=len(tables)<=200 or not primary_keys.keys()<=tables.keys():
        raise ValueError("Invalid schema inventory")
    for table,columns in tables.items():
        if not isinstance(table,str) or not table or not isinstance(columns,(list,tuple)) or not 1<=len(columns)<=200 or any(not isinstance(c,str) or not c for c in columns) or len(set(columns))!=len(columns):
            raise ValueError("Invalid required columns")
    for table,columns in primary_keys.items():
        if not isinstance(columns,(list,tuple)) or not columns or any(not isinstance(c,str) for c in columns) or len(set(columns))!=len(columns) or not set(columns)<=set(tables[table]):
            raise ValueError("Invalid primary key requirements")
    return SchemaReport(SchemaContract(tables,schema=schema).check(db),check_primary_keys(db,primary_keys,schema=schema))

def schema_release_contract(tables,primary_keys,*,schema=None):
    if not isinstance(tables,dict) or not 1<=len(tables)<=200 or not isinstance(primary_keys,dict) or not primary_keys.keys()<=tables.keys():raise ValueError("Invalid contract")
    def columns(values):
        if not isinstance(values,(list,tuple)) or not 1<=len(values)<=200 or any(not isinstance(c,str) or not c for c in values) or len(set(values))!=len(values):raise ValueError("Invalid columns")
        return tuple(values)
    if any(not isinstance(t,str) or not t for t in tables) or schema is not None and (not isinstance(schema,str) or not schema):raise ValueError("Invalid table or schema")
    tables={k:columns(v) for k,v in tables.items()};primary_keys={k:columns(v) for k,v in primary_keys.items()}
    if any(not set(v)<=set(tables[k]) for k,v in primary_keys.items()):raise ValueError("Invalid primary keys")
    return {"tables":tables,"primary_keys":primary_keys,"schema":schema}

def schema_release_digest(contract):
    import hashlib,json
    return hashlib.sha256(json.dumps(schema_release_contract(**contract),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def schema_release_inspect(db,contract):
    report=schema_gate(db,**schema_release_contract(**contract))
    return {"ready":report.ready,"tables":report.tables,"primary_keys":report.primary_keys,"digest":schema_release_digest(contract)}

def schema_release_require(db,contract):
    result=schema_release_inspect(db,contract)
    if not result["ready"]:raise RuntimeError("Schema release blocked")
    return result

def schema_release_merge(left,right):
    a,b=map(lambda r:schema_release_contract(**r),(left,right))
    if a["schema"]!=b["schema"]:raise ValueError("Schema mismatch")
    tables=dict(a["tables"]);keys=dict(a["primary_keys"])
    for k,v in b["tables"].items():tables[k]=tuple(dict.fromkeys((*tables.get(k,()),*v)))
    for k,v in b["primary_keys"].items():
        if k in keys and keys[k]!=v:raise ValueError("Conflicting primary key")
        keys[k]=v
    return schema_release_contract(tables,keys,schema=a["schema"])

def schema_release_changes(previous,current):
    a,b=map(lambda r:schema_release_contract(**r),(previous,current))
    x,y=a["tables"],b["tables"]
    return {"added":tuple(sorted(y.keys()-x.keys())),"removed":tuple(sorted(x.keys()-y.keys())),"columns_added":{k:tuple(sorted(set(y[k])-set(x[k]))) for k in sorted(x.keys()&y.keys()) if set(y[k])-set(x[k])},"columns_removed":{k:tuple(sorted(set(x[k])-set(y[k]))) for k in sorted(x.keys()&y.keys()) if set(x[k])-set(y[k])},"keys_changed":tuple(sorted(k for k in a["primary_keys"].keys()|b["primary_keys"].keys() if a["primary_keys"].get(k)!=b["primary_keys"].get(k))),"schema_changed":a["schema"]!=b["schema"]}

def schema_release_fleet(targets):
    if not isinstance(targets,dict) or not 1<=len(targets)<=50:raise ValueError("Invalid fleet")
    result={}
    for name,(db,contract) in targets.items():
        try:result[name]=schema_release_inspect(db,contract)
        except Exception as error:result[name]={"ready":False,"error_type":type(error).__name__}
    return result

def schema_release_unready(reports):
    return tuple(sorted(k for k,v in reports.items() if v.get("ready") is not True))

def schema_release_require_fleet(targets):
    reports=schema_release_fleet(targets)
    if schema_release_unready(reports):raise RuntimeError("Schema fleet blocked")
    return reports

def schema_release_select(contract,tables):
    contract=schema_release_contract(**contract)
    if not isinstance(tables,(list,tuple)) or len(set(tables))!=len(tables) or not set(tables)<=contract["tables"].keys():raise ValueError("Invalid selection")
    return schema_release_contract({k:contract["tables"][k] for k in tables},{k:v for k,v in contract["primary_keys"].items() if k in tables},schema=contract["schema"])
