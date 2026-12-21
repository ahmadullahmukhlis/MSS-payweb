"""Fluent, explicitly named schema operations for trusted migrations."""
import re
import sqlalchemy as sa

def identifier(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}",value):
        raise ValueError("Invalid schema identifier")
    return value

def names(values):
    if isinstance(values,str):values=(values,)
    result=tuple(identifier(v) for v in values)
    if not result or len(set(result))!=len(result):raise ValueError("Invalid column list")
    return result

class ColumnDefinition:
    def __init__(self,column):self.column=column
    def nullable(self,value=True):self.column.nullable=bool(value);return self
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
        if not 1<=precision<=38 or not 0<=scale<=precision:raise ValueError("Invalid decimal")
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
    def foreign(self,name,columns,table,references,on_delete=None):
        local,remote=names(columns),names(references)
        if len(local)!=len(remote):raise ValueError("Foreign key arity mismatch")
        table=identifier(table)
        if on_delete not in (None,"CASCADE","RESTRICT","SET NULL","NO ACTION"):raise ValueError("Invalid delete action")
        self.items.append(sa.ForeignKeyConstraint(local,[table+"."+c for c in remote],name=identifier(name),ondelete=on_delete))
    def index(self,name,columns,unique=False):
        self.indexes.append((identifier(name),names(columns),bool(unique)))

    def uuid_primary(self,name='id'):
        return self.column(name,sa.Uuid(),primary_key=True)

    def foreign_id(self,name,table,*,references='id',constraint_name,on_delete=None):
        column=self.big_integer(name)
        self.foreign(constraint_name,[name],table,[references],on_delete=on_delete)
        return column

    def foreign_uuid(self,name,table,*,references='id',constraint_name,on_delete=None):
        column=self.uuid(name)
        self.foreign(constraint_name,[name],table,[references],on_delete=on_delete)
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

class Schema:
    def __init__(self,operations):self.op=operations
    def create(self,table,callback):
        b=Blueprint(table);callback(b)
        self.op.create_table(b.table,*b.items)
        for name,columns,unique in b.indexes:self.op.create_index(name,b.table,list(columns),unique=unique)
    def drop(self,table):self.op.drop_table(identifier(table))
    def drop_if_exists(self,table):
        if self.has_table(table):self.drop(table)
    def rename(self,old,new):self.op.rename_table(identifier(old),identifier(new))
    def has_table(self,table):return sa.inspect(self.op.get_bind()).has_table(identifier(table))
    def has_column(self,table,column):
        return identifier(column) in {c["name"] for c in sa.inspect(self.op.get_bind()).get_columns(identifier(table))}
    def add(self,table,callback):
        b=Blueprint(table);callback(b)
        if b.indexes or any(not isinstance(c,sa.Column) or c.primary_key or c.unique or c.index for c in b.items):raise ValueError("Use explicit batch operations for constraints and indexes")
        with self.op.batch_alter_table(b.table) as batch:
            for column in b.items:batch.add_column(column)
    def drop_column(self,table,column):
        with self.op.batch_alter_table(identifier(table)) as batch:batch.drop_column(identifier(column))
    def rename_column(self,table,old,new):
        with self.op.batch_alter_table(identifier(table)) as batch:batch.alter_column(identifier(old),new_column_name=identifier(new))
    def create_index(self,table,name,columns,unique=False):self.op.create_index(identifier(name),identifier(table),list(names(columns)),unique=bool(unique))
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
        return set(names(selected))<=set(self.columns(table))

    def column_type(self,table,column):
        column=identifier(column)
        for c in sa.inspect(self.op.get_bind()).get_columns(identifier(table)):
            if c['name']==column: return str(c['type'])
        raise KeyError(column)

    def nullable_columns(self,table):
        return tuple(c['name'] for c in sa.inspect(self.op.get_bind()).get_columns(identifier(table)) if c['nullable'])

    def primary_columns(self,table):
        return tuple(sa.inspect(self.op.get_bind()).get_pk_constraint(identifier(table)).get('constrained_columns') or ())

    def index_names(self,table):
        return tuple(sorted(i['name'] for i in sa.inspect(self.op.get_bind()).get_indexes(identifier(table)) if i.get('name')))

    def has_index(self,table,name):
        return identifier(name) in self.index_names(table)

    def unique_column_groups(self,table):
        inspector=sa.inspect(self.op.get_bind())
        name=identifier(table)
        groups={tuple(row['column_names']) for row in inspector.get_unique_constraints(name) if row.get('column_names') and all(isinstance(c,str) for c in row['column_names'])}
        groups.update(tuple(row['column_names']) for row in inspector.get_indexes(name) if row.get('unique') and row.get('column_names') and all(isinstance(c,str) for c in row['column_names']))
        return tuple(sorted(groups))
