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
