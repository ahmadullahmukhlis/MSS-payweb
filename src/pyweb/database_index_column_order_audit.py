from sqlalchemy import inspect
from itertools import islice

def missing_indexes(db,table,required,*,schema=None,unique_only=False):
    if not isinstance(table,str) or not table or isinstance(required,(str,bytes)) or type(unique_only) is not bool:raise ValueError("Invalid index contract")
    raw=tuple(islice(required,1001))
    if len(raw)>1000:raise ValueError("Too many indexes")
    expected=set()
    for columns in raw:
        if isinstance(columns,(str,bytes)):raise ValueError("Invalid index contract")
        names=tuple(islice(columns,101))
        if not 1<=len(names)<=100 or any(not isinstance(c,str) or not c for c in names) or len(set(names))!=len(names):raise ValueError("Invalid index contract")
        expected.add(names)
    found={tuple(row.get("column_names") or ()) for row in inspect(db.engine).get_indexes(table,schema=schema) if not unique_only or row.get("unique")}
    return sorted(expected-found)

def index_inventory(db,table,*,schema=None):
    return tuple({"name":r["name"],"columns":tuple(r.get("column_names") or ()),"unique":bool(r.get("unique"))} for r in inspect(db.engine).get_indexes(table,schema=schema))

def index_prefix_covered(db,table,columns,*,schema=None,unique_only=False):
    columns=tuple(columns)
    if not columns or any(not isinstance(c,str) or not c for c in columns): raise ValueError("Invalid prefix")
    return any(row["columns"][:len(columns)]==columns and (not unique_only or row["unique"]) for row in index_inventory(db,table,schema=schema))

def index_missing_prefixes(db,table,required,**options):
    rows=tuple(islice(required,1001))
    if len(rows)>1000: raise ValueError("Too many prefixes")
    return tuple(tuple(c) for c in rows if not index_prefix_covered(db,table,c,**options))

def index_redundant_prefixes(db,table,*,schema=None):
    rows=index_inventory(db,table,schema=schema)
    return tuple((a["name"],b["name"]) for a in rows for b in rows if a is not b and not a["unique"] and a["columns"] and len(a["columns"])<len(b["columns"]) and b["columns"][:len(a["columns"])]==a["columns"])

def index_columns_by_name(db,table,name,*,schema=None):
    for row in index_inventory(db,table,schema=schema):
        if row["name"]==name: return row["columns"]
    raise KeyError(name)

def index_unique_names(db,table,*,schema=None):
    return tuple(r["name"] for r in index_inventory(db,table,schema=schema) if r["unique"])

def index_coverage_report(db,table,required,**options):
    rows=tuple(islice(required,1001))
    if len(rows)>1000: raise ValueError("Too many prefixes")
    missing=index_missing_prefixes(db,table,rows,**options)
    return {"required":len(rows),"covered":len(rows)-len(missing),"missing":missing}

def index_require_prefixes(db,table,required,**options):
    report=index_coverage_report(db,table,required,**options)
    if report["missing"]: raise ValueError("Index prefix contract mismatch")
    return report

def index_inventory_diff(before,after):
    a={r["name"]:r for r in before}; b={r["name"]:r for r in after}
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def index_schema_inventory(db,*,schema=None):
    return {table:index_inventory(db,table,schema=schema) for table in inspect(db.engine).get_table_names(schema=schema)}

def index_contract(columns,*,unique=None,match='exact'):
    if not isinstance(columns,(list,tuple)) or not 1<=len(columns)<=100 or any(not isinstance(c,str) or not c for c in columns) or len(set(columns))!=len(columns) or unique is not None and type(unique) is not bool or match not in ('exact','prefix'):raise ValueError('Invalid index contract')
    if unique is True and match=='prefix':raise ValueError('Unique prefix is not a uniqueness guarantee')
    return {'columns':tuple(columns),'unique':unique,'match':match}

def index_contracts(contracts):
    if not isinstance(contracts,(list,tuple)) or len(contracts)>1000 or any(not isinstance(c,dict) for c in contracts):raise ValueError('Invalid contracts')
    return tuple(index_contract(**c) for c in contracts)

def matching_index_names(inventory,contract):
    contract=index_contract(**contract);cols=contract['columns'];matches=[]
    for row in inventory:
        actual=tuple(row['columns'])
        if any(not isinstance(c,str) for c in actual):continue
        if contract['unique'] is not None and row['unique'] is not contract['unique']:continue
        if (actual==cols if contract['match']=='exact' else actual[:len(cols)]==cols):matches.append(row['name'])
    return tuple(sorted(matches))

def index_contract_report(inventory,contracts):
    return tuple({'contract':c,'matches':matching_index_names(inventory,c)} for c in index_contracts(contracts))

def index_contract_failures(inventory,contracts):
    return tuple(row['contract'] for row in index_contract_report(inventory,contracts) if not row['matches'])

def require_index_contracts(inventory,contracts):
    report=index_contract_report(inventory,contracts)
    if any(not r['matches'] for r in report):raise RuntimeError('Index contract mismatch')
    return report

def index_duplicate_signatures(inventory):
    groups={}
    for row in inventory:
        cols=tuple(row['columns'])
        if cols and all(isinstance(c,str) for c in cols):groups.setdefault((cols,row['unique']),[]).append(row['name'])
    return tuple(tuple(sorted(names)) for names in groups.values() if len(names)>1)

def index_table_contract_report(db,table,contracts,*,schema=None):
    return index_contract_report(index_inventory(db,table,schema=schema),contracts)

def index_schema_contract_report(db,contracts,*,schema=None):
    if not isinstance(contracts,dict) or len(contracts)>1000 or any(not isinstance(k,str) or not k for k in contracts):raise ValueError('Invalid table contracts')
    return {table:index_table_contract_report(db,table,value,schema=schema) for table,value in contracts.items()}

def require_index_schema_contracts(db,contracts,*,schema=None):
    report=index_schema_contract_report(db,contracts,schema=schema)
    if any(not r['matches'] for records in report.values() for r in records):raise RuntimeError('Schema index contract mismatch')
    return report
