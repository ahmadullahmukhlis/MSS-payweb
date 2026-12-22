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

def schema_release_document(*,tables,primary_keys,schema=None):
    if not isinstance(tables,dict) or not isinstance(primary_keys,dict) or not 1<=len(tables)<=200 or not primary_keys.keys()<=tables.keys() or schema is not None and (not isinstance(schema,str) or not schema): raise ValueError('Invalid schema contract')
    result={}
    for key,cols in tables.items():
        if not isinstance(key,str) or not key or not isinstance(cols,(tuple,list)) or not 1<=len(cols)<=200 or any(not isinstance(c,str) or not c for c in cols) or len(set(cols))!=len(cols): raise ValueError('Invalid table requirements')
        result[key]=tuple(cols)
    keys={}
    for key,cols in primary_keys.items():
        if not isinstance(cols,(list,tuple)) or not cols or any(not isinstance(c,str) for c in cols) or len(set(cols))!=len(cols) or not set(cols)<=set(result[key]): raise ValueError('Invalid key requirements')
        keys[key]=tuple(cols)
    return {'tables':result,'primary_keys':keys,'schema':schema}

def schema_release_digest(document):
    import hashlib,json
    return hashlib.sha256(json.dumps(schema_release_document(**document),sort_keys=True,separators=(',',':')).encode()).hexdigest()

def schema_release_check(db,document):
    return schema_gate(db,**schema_release_document(**document))

def schema_release_report(report):
    if not isinstance(report,SchemaReport): raise TypeError('Expected schema report')
    return {'ready':report.ready,'table_failures':tuple(sorted(report.tables)),'primary_key_failures':tuple(sorted(report.primary_keys))}

def schema_release_require(db,document):
    report=schema_release_check(db,document);report.require();return report

def schema_release_merge(*documents):
    if not 1<=len(documents)<=32: raise ValueError('Invalid contract inventory')
    rows=[schema_release_document(**v) for v in documents];schema=rows[0]['schema'];tables={};keys={}
    for row in rows:
        if row['schema']!=schema: raise ValueError('Schema mismatch')
        for table,cols in row['tables'].items(): tables[table]=tuple(dict.fromkeys((*tables.get(table,()),*cols)))
        for table,cols in row['primary_keys'].items():
            if table in keys and keys[table]!=cols: raise ValueError('Conflicting primary keys')
            keys[table]=cols
    return schema_release_document(tables=tables,primary_keys=keys,schema=schema)

def schema_release_changes(before,after):
    a,b=map(lambda d:schema_release_document(**d),(before,after));x,y=a['tables'],b['tables']
    return {'added':tuple(sorted(y.keys()-x.keys())),'removed':tuple(sorted(x.keys()-y.keys())),'changed':tuple(sorted(k for k in x.keys()&y.keys() if set(x[k])!=set(y[k]) or a['primary_keys'].get(k)!=b['primary_keys'].get(k))),'schema_changed':a['schema']!=b['schema']}

def schema_release_fleet(databases,document):
    if not isinstance(databases,dict) or not 1<=len(databases)<=100 or any(not isinstance(k,str) or not k for k in databases): raise ValueError('Invalid database inventory')
    row=schema_release_document(**document)
    return {k:schema_release_check(v,row) for k,v in databases.items()}

def schema_release_fleet_require(databases,document):
    rows=schema_release_fleet(databases,document)
    for report in rows.values(): report.require()
    return rows

def schema_release_fleet_report(databases,document):
    rows=schema_release_fleet(databases,document)
    return {'ready':all(v.ready for v in rows.values()),'databases':{k:schema_release_report(v) for k,v in rows.items()}}
