"""Fluent, explicitly named schema operations for trusted migrations."""
import re
import sqlalchemy as sa

def identifier(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}",value):
        raise ValueError("Invalid schema identifier")
    return value

def names(values):
    from collections.abc import Mapping
    from itertools import islice
    if isinstance(values,str):values=(values,)
    if isinstance(values,(bytes,Mapping)):raise ValueError("Invalid column list")
    try:result=tuple(identifier(v) for v in islice(iter(values),101))
    except TypeError:raise ValueError("Invalid column list") from None
    if len(result)>100:raise ValueError("Column list exceeds budget")
    if not result or len(set(result))!=len(result):raise ValueError("Invalid column list")
    return result

class ColumnDefinition:
    def __init__(self,column):self.column=column
    def nullable(self,value=True):
        if type(value) is not bool:raise ValueError("Invalid nullable flag")
        self.column.nullable=value;return self
    def default(self,value):
        if not isinstance(value,str):raise TypeError("Server literal defaults must be strings")
        self.column.server_default=sa.DefaultClause(value)
        return self
    def unique(self):self.column.unique=True;return self
    def index(self):self.column.index=True;return self

class Blueprint:
    def __init__(self,table):
        self.table=identifier(table);self.items=[];self.indexes=[]
    def column(self,name,kind,**options):
        name=identifier(name)
        if any(isinstance(c,sa.Column) and c.name==name for c in self.items):raise ValueError("Duplicate column")
        c=sa.Column(name,kind,**options);self.items.append(c)
        return ColumnDefinition(c)
    def id(self,name="id"):return self.column(name,sa.Integer(),primary_key=True)
    def integer(self,name):return self.column(name,sa.Integer(),nullable=False)
    def big_integer(self,name):return self.column(name,sa.BigInteger(),nullable=False)
    def string(self,name,length=255):
        if type(length) is not int or not 1<=length<=65535:raise ValueError("Invalid length")
        return self.column(name,sa.String(length),nullable=False)
    def text(self,name):return self.column(name,sa.Text(),nullable=False)
    def boolean(self,name):return self.column(name,sa.Boolean(),nullable=False)
    def decimal(self,name,precision=12,scale=2):
        if type(precision) is not int or type(scale) is not int or not 1<=precision<=38 or not 0<=scale<=precision:raise ValueError("Invalid decimal")
        return self.column(name,sa.Numeric(precision,scale),nullable=False)
    def json(self,name):return self.column(name,sa.JSON(),nullable=False)
    def uuid(self,name):return self.column(name,sa.Uuid(),nullable=False)
    def date(self,name):return self.column(name,sa.Date(),nullable=False)
    def timestamp(self,name):return self.column(name,sa.DateTime(timezone=True),nullable=False)
    def small_integer(self,name):
        return self.column(name,sa.SmallInteger(),nullable=False)

    def float(self,name):
        return self.column(name,sa.Float(),nullable=False)

    def double(self,name):
        return self.column(name,sa.Double(),nullable=False)

    def binary(self,name,length=None):
        if length is not None and (type(length) is not int or length<1): raise ValueError('Invalid length')
        return self.column(name,sa.LargeBinary(length),nullable=False)

    def char(self,name,length=1):
        if type(length) is not int or not 1<=length<=255: raise ValueError('Invalid length')
        return self.column(name,sa.CHAR(length),nullable=False)

    def time(self,name,*,timezone=False):
        if type(timezone) is not bool: raise ValueError('Invalid timezone policy')
        return self.column(name,sa.Time(timezone=timezone),nullable=False)

    def datetime(self,name):
        return self.column(name,sa.DateTime(timezone=False),nullable=False)

    def interval(self,name):
        return self.column(name,sa.Interval(),nullable=False)

    def enum(self,name,values,*,constraint_name):
        if not isinstance(values,(tuple,list)) or not 1<=len(values)<=100 or any(not isinstance(v,str) or not 1<=len(v)<=100 for v in values) or len(set(values))!=len(values): raise ValueError('Invalid enum values')
        return self.column(name,sa.Enum(*values,name=identifier(constraint_name),native_enum=False,create_constraint=True,validate_strings=True),nullable=False)

    def unicode_string(self,name,length=255):
        if type(length) is not int or not 1<=length<=65535: raise ValueError('Invalid length')
        return self.column(name,sa.Unicode(length),nullable=False)

    def timestamps(self):
        self.timestamp("created_at").nullable()
        self.timestamp("updated_at").nullable()
    def soft_deletes(self):return self.timestamp("deleted_at").nullable()
    def unique(self,name,columns):
        self.items.append(sa.UniqueConstraint(*names(columns),name=identifier(name)))
    def primary(self,name,columns):
        self.items.append(sa.PrimaryKeyConstraint(*names(columns),name=identifier(name)))
    def foreign(self,name,columns,table,references,on_delete=None,*,on_update=None):
        local,remote=names(columns),names(references)
        if len(local)!=len(remote):raise ValueError("Foreign key arity mismatch")
        table=identifier(table)
        actions=(None,"CASCADE","RESTRICT","SET NULL","NO ACTION")
        if on_delete not in actions or on_update not in actions:raise ValueError("Invalid referential action")
        self.items.append(sa.ForeignKeyConstraint(local,[table+"."+c for c in remote],name=identifier(name),ondelete=on_delete,onupdate=on_update))
    def index(self,name,columns,unique=False):
        if type(unique) is not bool:raise ValueError("Invalid unique flag")
        self.indexes.append((identifier(name),names(columns),unique))

    def uuid_primary(self,name='id'):
        return self.column(name,sa.Uuid(),primary_key=True)

    def foreign_id(self,name,table,*,references='id',constraint_name,on_delete=None,on_update=None,big=True):
        if type(big) is not bool:raise ValueError("Invalid foreign key size")
        column=self.big_integer(name) if big else self.integer(name)
        self.foreign(constraint_name,[name],table,[references],on_delete=on_delete,on_update=on_update)
        return column

    def foreign_uuid(self,name,table,*,references='id',constraint_name,on_delete=None,on_update=None):
        column=self.uuid(name)
        self.foreign(constraint_name,[name],table,[references],on_delete=on_delete,on_update=on_update)
        return column

    def morphs(self,name,*,index_name,nullable=False):
        name=identifier(name)
        if type(nullable) is not bool: raise ValueError('Invalid nullable flag')
        kind=self.string(name+'_type',100).nullable(nullable);identity=self.big_integer(name+'_id').nullable(nullable)
        self.index(index_name,[name+'_type',name+'_id'])
        return kind,identity

    def uuid_morphs(self,name,*,index_name,nullable=False):
        name=identifier(name)
        if type(nullable) is not bool: raise ValueError('Invalid nullable flag')
        kind=self.string(name+'_type',100).nullable(nullable);identity=self.uuid(name+'_id').nullable(nullable)
        self.index(index_name,[name+'_type',name+'_id'])
        return kind,identity

    def remember_token(self,name='remember_token',length=100):
        return self.string(name,length).nullable()

    def unsigned_integer(self,name,*,constraint_name):
        column=self.integer(name)
        self.items.append(sa.CheckConstraint(column.column>=0,name=identifier(constraint_name)))
        return column

    def unsigned_big_integer(self,name,*,constraint_name):
        column=self.big_integer(name)
        self.items.append(sa.CheckConstraint(column.column>=0,name=identifier(constraint_name)))
        return column

    def json_nullable(self,name):
        return self.json(name).nullable()

    def column_names(self):
        return tuple(c.name for c in self.items if isinstance(c,sa.Column))

def _build(table,callback):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError("Expected schema callback")
    b=Blueprint(table);sync_call(callback,b)
    return b

def _validate_creation(blueprint):
    columns={c.name:c for c in blueprint.items if isinstance(c,sa.Column)}
    if not columns:raise ValueError("Expected table columns")
    identifiers=[]
    for item in blueprint.items:
        if isinstance(item,sa.Column):continue
        if item.name is not None:identifiers.append(item.name)
        # Unbound constraints hold their named columns in pending_colargs.
        selected=tuple(c if isinstance(c,str) else c.name for c in getattr(item,"_pending_colargs",()) if isinstance(c,(str,sa.Column)))
        if any(k not in columns for k in selected):raise ValueError("Unknown constraint column")
        if isinstance(item,sa.ForeignKeyConstraint) and (item.ondelete=="SET NULL" or item.onupdate=="SET NULL") and any(not columns[k].nullable for k in selected):raise ValueError("SET NULL requires nullable columns")
    for name,selected,_ in blueprint.indexes:
        identifiers.append(name)
        if any(k not in columns for k in selected):raise ValueError("Unknown index column")
    if len(set(identifiers))!=len(identifiers):raise ValueError("Duplicate constraint or index name")

class Schema:
    def __init__(self,operations):self.op=operations
    def create(self,table,callback):
        b=_build(table,callback);_validate_creation(b)
        self.op.create_table(b.table,*b.items)
        for name,columns,unique in b.indexes:self.op.create_index(name,b.table,list(columns),unique=unique)
    def drop(self,table):self.op.drop_table(identifier(table))
    def drop_if_exists(self,table):
        table=identifier(table)
        if table in sa.inspect(self.op.get_bind()).get_table_names():self.drop(table)
    def rename(self,old,new):self.op.rename_table(identifier(old),identifier(new))
    def rename_if_exists(self,old,new):
        """Rename a table only when its source exists and destination is absent."""
        old,new=identifier(old),identifier(new)
        if old==new:raise ValueError("Source and destination tables must differ")
        inspector=sa.inspect(self.op.get_bind())
        if old not in inspector.get_table_names():return False
        if inspector.has_table(new):raise ValueError("Destination table already exists")
        self.rename(old,new)
        return True
    def has_table(self,table):return sa.inspect(self.op.get_bind()).has_table(identifier(table))
    def has_column(self,table,column):
        table,column=identifier(table),identifier(column)
        inspector=sa.inspect(self.op.get_bind())
        return inspector.has_table(table) and column in {c["name"] for c in inspector.get_columns(table)}
    def add(self,table,callback):
        b=_build(table,callback)
        if b.indexes or any(not isinstance(c,sa.Column) or c.primary_key or c.unique or c.index for c in b.items):raise ValueError("Use explicit batch operations for constraints and indexes")
        with self.op.batch_alter_table(b.table) as batch:
            for column in b.items:batch.add_column(column)
    def drop_column(self,table,column):
        with self.op.batch_alter_table(identifier(table)) as batch:batch.drop_column(identifier(column))
    def rename_column(self,table,old,new):
        with self.op.batch_alter_table(identifier(table)) as batch:batch.alter_column(identifier(old),new_column_name=identifier(new))
    def rename_column_if_exists(self,table,old,new):
        """Rename an existing column without overwriting another column."""
        table,old,new=identifier(table),identifier(old),identifier(new)
        if old==new:raise ValueError("Source and destination columns must differ")
        if table not in sa.inspect(self.op.get_bind()).get_table_names():return False
        available=set(self.columns(table))
        if old not in available:return False
        if new in available:raise ValueError("Destination column already exists")
        self.rename_column(table,old,new)
        return True

    def create_index(self,table,name,columns,unique=False):
        if type(unique) is not bool:raise ValueError("Invalid unique flag")
        self.op.create_index(identifier(name),identifier(table),list(names(columns)),unique=unique)

    def create_index_if_missing(self,table,name,columns,*,unique=False):
        """Create an index only when absent, rejecting incompatible existing definitions."""
        table,name,columns=identifier(table),identifier(name),names(columns)
        if type(unique) is not bool:raise ValueError("Invalid unique flag")
        inspector=sa.inspect(self.op.get_bind())
        if table not in inspector.get_table_names():raise ValueError("Table does not exist")
        if not self.has_columns(table,columns):raise ValueError("Unknown index column")
        for row in inspector.get_indexes(table):
            if row.get("name")==name:
                options=row.get("dialect_options") or {}
                partial=any(key.endswith("_where") and value is not None for key,value in options.items())
                if partial or tuple(row.get("column_names") or ())!=columns or bool(row.get("unique"))!=unique:
                    raise ValueError("Existing index definition differs")
                return False
        self.create_index(table,name,columns,unique=unique)
        return True

    def add_unique(self,table,name,columns):
        """Add an explicit named unique constraint to an existing table."""
        table,name,columns=identifier(table),identifier(name),names(columns)
        if not self.has_columns(table,columns):raise ValueError("Unknown constraint column")
        with self.op.batch_alter_table(table) as batch:batch.create_unique_constraint(name,list(columns))

    def add_unique_if_missing(self,table,name,columns):
        """Add a named unique constraint or verify its existing definition."""
        table,name,columns=identifier(table),identifier(name),names(columns)
        inspector=sa.inspect(self.op.get_bind())
        if table not in inspector.get_table_names():raise ValueError("Table does not exist")
        if not self.has_columns(table,columns):
            raise ValueError("Unknown constraint column")
        for row in inspector.get_unique_constraints(table):
            if row.get("name")==name:
                if tuple(row.get("column_names") or ())!=columns:
                    raise ValueError("Existing unique constraint definition differs")
                return False
        self.add_unique(table,name,columns)
        return True

    def drop_constraint(self,table,name,*,kind):
        """Remove an explicit named constraint using the dialect batch API."""
        if kind not in ("unique","foreignkey","check","primary"):raise ValueError("Invalid constraint type")
        with self.op.batch_alter_table(identifier(table)) as batch:batch.drop_constraint(identifier(name),type_=kind)
    def drop_constraint_if_exists(self,table,name,*,kind):
        """Drop a reflected named constraint only if its type and name match."""
        table,name=identifier(table),identifier(name)
        if kind not in ("unique","foreignkey","check","primary"):
            raise ValueError("Invalid constraint type")
        inspector=sa.inspect(self.op.get_bind())
        if table not in inspector.get_table_names():return False
        if kind=="primary":
            constraints=[inspector.get_pk_constraint(table)]
        else:
            getters={"unique":inspector.get_unique_constraints,
                     "foreignkey":inspector.get_foreign_keys,
                     "check":inspector.get_check_constraints}
            constraints=getters[kind](table)
        if not any(row.get("name")==name for row in constraints):return False
        self.drop_constraint(table,name,kind=kind)
        return True

    def drop_index(self,table,name):self.op.drop_index(identifier(name),table_name=identifier(table))
    def batch(self,table):
        """Native Alembic batch API for advanced constraints and type changes."""
        return self.op.batch_alter_table(identifier(table))

    def tables(self):
        return tuple(sorted(sa.inspect(self.op.get_bind()).get_table_names()))

    def views(self):
        return tuple(sorted(sa.inspect(self.op.get_bind()).get_view_names()))

    def columns(self,table):
        return tuple(c['name'] for c in sa.inspect(self.op.get_bind()).get_columns(identifier(table)))

    def has_columns(self,table,selected):
        table=identifier(table)
        selected=names(selected)
        return self.has_table(table) and set(selected)<=set(self.columns(table))

    def column_type(self,table,column):
        table,column=identifier(table),identifier(column)
        inspector=sa.inspect(self.op.get_bind())
        if not inspector.has_table(table):raise KeyError(column)
        for c in inspector.get_columns(table):
            if c['name']==column: return str(c['type'])
        raise KeyError(column)

    def nullable_columns(self,table):
        return tuple(c['name'] for c in sa.inspect(self.op.get_bind()).get_columns(identifier(table)) if c['nullable'])

    def primary_columns(self,table):
        return tuple(sa.inspect(self.op.get_bind()).get_pk_constraint(identifier(table)).get('constrained_columns') or ())

    def index_names(self,table):
        return tuple(sorted(i['name'] for i in sa.inspect(self.op.get_bind()).get_indexes(identifier(table)) if i.get('name')))

    def has_index(self,table,name):
        table,name=identifier(table),identifier(name)
        return table in sa.inspect(self.op.get_bind()).get_table_names() and name in self.index_names(table)

    def unique_column_groups(self,table):
        inspector=sa.inspect(self.op.get_bind())
        name=identifier(table)
        groups={tuple(row['column_names']) for row in inspector.get_unique_constraints(name) if row.get('column_names') and all(isinstance(c,str) for c in row['column_names'])}
        for row in inspector.get_indexes(name):
            options=row.get("dialect_options") or {}
            partial=any(key.endswith("_where") and value is not None for key,value in options.items())
            if not partial and row.get("unique") and row.get("column_names") and all(isinstance(c,str) for c in row["column_names"]):
                groups.add(tuple(row["column_names"]))
        return tuple(sorted(groups))

    def table_exists_all(self,tables):
        return all(self.has_table(table) for table in names(tables))

    def missing_tables(self,tables):
        return tuple(t for t in names(tables) if not self.has_table(t))

    def required_columns(self,table):
        return tuple(c['name'] for c in sa.inspect(self.op.get_bind()).get_columns(identifier(table)) if not c['nullable'])

    def column_defaults(self,table):
        return {c['name']:c['default'] for c in sa.inspect(self.op.get_bind()).get_columns(identifier(table)) if c.get('default') is not None}

    def foreign_keys(self,table):
        return tuple({'name':r.get('name'),'columns':tuple(r['constrained_columns']),'table':r['referred_table'],'references':tuple(r['referred_columns'])} for r in sa.inspect(self.op.get_bind()).get_foreign_keys(identifier(table)))

    def index_columns(self,table,index):
        index=identifier(index)
        for row in sa.inspect(self.op.get_bind()).get_indexes(identifier(table)):
            if row.get('name')==index: return tuple(row['column_names'])
        raise KeyError(index)

    def drop_index_if_exists(self,table,name):
        if not self.has_index(table,name): return False
        self.drop_index(table,name)
        return True

    def drop_column_if_exists(self,table,column):
        table,column=identifier(table),identifier(column)
        if table not in sa.inspect(self.op.get_bind()).get_table_names():return False
        if not self.has_column(table,column):return False
        self.drop_column(table,column)
        return True

    def create_if_missing(self,table,callback):
        table=identifier(table)
        inspector=sa.inspect(self.op.get_bind())
        if table in inspector.get_table_names():return False
        if inspector.has_table(table):raise ValueError("Schema name occupied by a non-table object")
        self.create(table,callback)
        return True

    def add_if_missing(self,table,column,callback):
        table,column=identifier(table),identifier(column)
        if table not in sa.inspect(self.op.get_bind()).get_table_names():raise ValueError("Table does not exist")
        if self.has_column(table,column): return False
        b=_build(table,callback)
        if len(b.items)!=1 or not isinstance(b.items[0],sa.Column) or b.items[0].name!=identifier(column) or b.indexes or b.items[0].primary_key or b.items[0].unique or b.items[0].index: raise ValueError('Expected one plain column')
        with self.op.batch_alter_table(b.table) as batch: batch.add_column(b.items[0])
        return True

    def has_view(self, view):
        return identifier(view) in self.views()

    def missing_columns(self, table, selected):
        table=identifier(table)
        selected=names(selected)
        available=set(self.columns(table)) if self.has_table(table) else set()
        return tuple(name for name in selected if name not in available)

    def column_definition(self, table, column):
        """Return a portable reflected column description."""
        table,column=identifier(table),identifier(column)
        inspector=sa.inspect(self.op.get_bind())
        if not inspector.has_table(table):raise KeyError(column)
        for row in inspector.get_columns(table):
            if row['name'] == column:
                return {'name': column, 'type': str(row['type']),
                        'nullable': bool(row['nullable']), 'default': row.get('default')}
        raise KeyError(column)

    def unique_indexes(self, table):
        return tuple(sorted(row['name'] for row in
                            sa.inspect(self.op.get_bind()).get_indexes(identifier(table))
                            if row.get('unique') and row.get('name')))

    def nonunique_indexes(self, table):
        return tuple(sorted(row['name'] for row in
                            sa.inspect(self.op.get_bind()).get_indexes(identifier(table))
                            if not row.get('unique') and row.get('name')))

    def check_constraints(self, table):
        """Reflect named and unnamed check constraints without executing SQL text."""
        rows = sa.inspect(self.op.get_bind()).get_check_constraints(identifier(table))
        return tuple({'name': row.get('name'), 'sqltext': row['sqltext']} for row in rows)

    def foreign_key_names(self, table):
        return tuple(sorted(row['name'] for row in self.foreign_keys(table) if row['name']))

    def has_foreign_key(self, table, name):
        table,name=identifier(table),identifier(name)
        return table in sa.inspect(self.op.get_bind()).get_table_names() and name in self.foreign_key_names(table)

    def primary_key_name(self, table):
        return sa.inspect(self.op.get_bind()).get_pk_constraint(identifier(table)).get('name')

    def foreign_key_target(self, table, name):
        table,name=identifier(table),identifier(name)
        if table not in sa.inspect(self.op.get_bind()).get_table_names():
            raise KeyError(name)
        for row in self.foreign_keys(table):
            if row['name'] == name:
                return row['table'], row['references']
        raise KeyError(name)
