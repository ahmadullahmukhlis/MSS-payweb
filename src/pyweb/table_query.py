"""Explicit SQLAlchemy Core table query builder for trusted application code."""
from sqlalchemy import Table,select,func

class TableQuery:
    def __init__(self,session,table,statement=None,*,row_limit=None):
        if not isinstance(table,Table): raise TypeError('Expected SQLAlchemy Table')
        self.session=session
        self.table=table
        self.statement=select(table) if statement is None else statement
        self._row_limit=row_limit

    def _column(self,name):
        if not isinstance(name,str) or name not in self.table.c: raise ValueError('Unknown table column')
        return self.table.c[name]

    def _new(self,statement,*,row_limit=None,changed=False):
        return TableQuery(self.session,self.table,statement,row_limit=row_limit if changed else self._row_limit)

    def where(self,name,value):
        return self._new(self.statement.where(self._column(name)==value))

    def where_in(self,name,values):
        if not isinstance(values,(tuple,list)) or len(values)>1000: raise ValueError('Invalid IN values')
        return self._new(self.statement.where(self._column(name).in_(values)))

    def where_null(self,name,*,negate=False):
        if type(negate) is not bool: raise TypeError('Expected boolean null policy')
        column=self._column(name)
        return self._new(self.statement.where(column.is_not(None) if negate else column.is_(None)))

    def select(self,*names):
        if not 1<=len(names)<=100 or len(set(names))!=len(names): raise ValueError('Invalid projection')
        columns=tuple(map(self._column,names))
        return self._new(self.statement.with_only_columns(*columns,maintain_column_froms=True))

    def order_by(self,name,*,descending=False):
        if type(descending) is not bool: raise TypeError('Expected boolean order')
        column=self._column(name)
        return self._new(self.statement.order_by(column.desc() if descending else column.asc()))

    def limit(self,count):
        if type(count) is not int or not 0<=count<=10000: raise ValueError('Invalid limit')
        return self._new(self.statement.limit(count),row_limit=count,changed=True)

    def offset(self,count):
        if type(count) is not int or not 0<=count<2**63: raise ValueError('Invalid offset')
        return self._new(self.statement.offset(count))

    def get(self):
        return [dict(row) for row in self.session.execute(self.statement).mappings()]

    def first(self):
        if self._row_limit==0: return None
        row=self.session.execute(self.statement.limit(1)).mappings().first()
        return dict(row) if row is not None else None

    def count(self):
        rows=self.statement.order_by(None).subquery()
        return self.session.scalar(select(func.count()).select_from(rows))

    def where_not(self, name, value):
        return self._new(self.statement.where(self._column(name) != value))

    def where_not_in(self, name, values):
        if not isinstance(values, (tuple, list)) or len(values) > 1000:
            raise ValueError("Invalid NOT IN values")
        return self._new(self.statement.where(self._column(name).not_in(values)))

    def where_between(self, name, lower, upper):
        return self._new(self.statement.where(self._column(name).between(lower, upper)))

    def where_compare(self, name, operator, value):
        column = self._column(name)
        operations = {"lt": column.__lt__, "le": column.__le__, "gt": column.__gt__, "ge": column.__ge__}
        if operator not in operations:
            raise ValueError("Invalid comparison")
        return self._new(self.statement.where(operations[operator](value)))

    def where_contains(self, name, value):
        if not isinstance(value, str):
            raise TypeError("Expected string")
        return self._new(self.statement.where(self._column(name).contains(value, autoescape=True)))

    def where_any_equal(self, values):
        from sqlalchemy import or_
        if not isinstance(values, dict) or not 1 <= len(values) <= 100:
            raise ValueError("Invalid predicate selection")
        return self._new(self.statement.where(or_(*(self._column(k) == v for k, v in values.items()))))

    def distinct(self):
        return self._new(self.statement.distinct())

    def reorder(self, name, *, descending=False):
        return self._new(self.statement.order_by(None)).order_by(name, descending=descending)

    def pluck(self, name):
        statement = self.statement.with_only_columns(self._column(name), maintain_column_froms=True)
        return list(self.session.scalars(statement))

    def exists(self):
        return bool(self.session.scalar(select(self.statement.order_by(None).exists())))
