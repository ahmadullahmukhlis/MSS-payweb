from sqlalchemy import ForeignKeyConstraint,UniqueConstraint,CheckConstraint,PrimaryKeyConstraint,MetaData

def _constraints(metadata,include_primary_keys):
    if not isinstance(metadata,MetaData) or type(include_primary_keys) is not bool:raise ValueError("Invalid naming audit")
    types=(ForeignKeyConstraint,UniqueConstraint,CheckConstraint)
    if include_primary_keys:types=(*types,PrimaryKeyConstraint)
    return [(table,c) for table in metadata.tables.values() for c in table.constraints if isinstance(c,types) and (not isinstance(c,PrimaryKeyConstraint) or len(c.columns)>0)]

def unnamed_constraints(metadata,*,include_primary_keys=False):
    return sorted((table.fullname,type(c).__name__) for table,c in _constraints(metadata,include_primary_keys) if not c.name)

def duplicate_constraint_names(metadata,*,include_primary_keys=False):
    groups={}
    for table,c in _constraints(metadata,include_primary_keys):
        if c.name:groups.setdefault((table.schema or "",str(c.name)),[]).append(table.fullname)
    return {key:sorted(tables) for key,tables in sorted(groups.items()) if len(tables)>1}
