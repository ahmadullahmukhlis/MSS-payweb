"""Read-only SQLAlchemy database assertions for integration tests."""
from collections.abc import Mapping
from sqlalchemy import select,func,inspect

class DatabaseAssertions:
    def __init__(self,session,model):
        self.session=session
        self.model=model
        self.mapper=inspect(model)
        if self.mapper.persist_selectable is not self.mapper.local_table:
            raise ValueError('Expected single-table mapped model')

    def _column(self,name):
        if not isinstance(name,str) or name not in self.mapper.column_attrs:
            raise ValueError('Unknown mapped column')
        return getattr(self.model,name)

    def _conditions(self,match):
        if not isinstance(match,Mapping) or len(match)>100:
            raise ValueError('Invalid assertion fields')
        return tuple(self._column(k)==v for k,v in match.items())

    def _count(self,match):
        return self.session.scalar(select(func.count()).select_from(self.model).where(*self._conditions(match)))

    def assert_has(self,match):
        if not self._count(match): raise AssertionError('Expected database row')
        return self

    def assert_missing(self,match):
        if self._count(match): raise AssertionError('Unexpected database row')
        return self

    def assert_count(self,expected,match=None):
        if type(expected) is not int or expected<0: raise ValueError('Invalid row count')
        if self._count({} if match is None else match)!=expected: raise AssertionError('Unexpected database count')
        return self

    def assert_empty(self):
        return self.assert_count(0)

    def assert_not_empty(self):
        if self._count({})==0: raise AssertionError('Expected database rows')
        return self

    def assert_soft_deleted(self,match):
        if 'deleted_at' in match: raise ValueError('Reserved lifecycle field')
        stmt=select(func.count()).select_from(self.model).where(*self._conditions(match),self._column('deleted_at').is_not(None))
        if not self.session.scalar(stmt): raise AssertionError('Expected soft-deleted row')
        return self

    def assert_not_soft_deleted(self,match):
        if 'deleted_at' in match: raise ValueError('Reserved lifecycle field')
        stmt=select(func.count()).select_from(self.model).where(*self._conditions(match),self._column('deleted_at').is_(None))
        if not self.session.scalar(stmt): raise AssertionError('Expected active row')
        return self

    def assert_distinct_count(self,column,expected):
        if type(expected) is not int or expected<0: raise ValueError('Invalid distinct count')
        if self.session.scalar(select(func.count(self._column(column).distinct())))!=expected:
            raise AssertionError('Unexpected distinct count')
        return self

    def assert_sum(self,column,expected,match=None):
        stmt=select(func.sum(self._column(column))).where(*self._conditions({} if match is None else match))
        if self.session.scalar(stmt)!=expected: raise AssertionError('Unexpected aggregate sum')
        return self

    def assert_value(self,column,expected,match):
        stmt=select(self._column(column)).where(*self._conditions(match)).limit(2)
        rows=self.session.execute(stmt).all()
        if len(rows)!=1 or rows[0][0]!=expected: raise AssertionError('Expected exactly one matching value')
        return self

    def _assert_aggregate(self,aggregate,column,expected,match):
        stmt=select(aggregate(self._column(column))).where(*self._conditions({} if match is None else match))
        if self.session.scalar(stmt)!=expected: raise AssertionError('Unexpected aggregate')
        return self

    def assert_min(self,column,expected,match=None):
        return self._assert_aggregate(func.min,column,expected,match)

    def assert_max(self,column,expected,match=None):
        return self._assert_aggregate(func.max,column,expected,match)

    def assert_average(self,column,expected,match=None):
        return self._assert_aggregate(func.avg,column,expected,match)

    def assert_at_least(self,expected,match=None):
        if type(expected) is not int or expected<0: raise ValueError('Invalid count')
        if self._count({} if match is None else match)<expected: raise AssertionError('Too few rows')
        return self

    def assert_at_most(self,expected,match=None):
        if type(expected) is not int or expected<0: raise ValueError('Invalid count')
        if self._count({} if match is None else match)>expected: raise AssertionError('Too many rows')
        return self

    def assert_unique(self,column,match=None):
        from sqlalchemy import select,func
        col=self._column(column)
        stmt=select(col).where(*self._conditions({} if match is None else match)).group_by(col).having(func.count()>1).limit(1)
        if self.session.execute(stmt).first() is not None: raise AssertionError('Duplicate values')
        return self

    def assert_all_nonnull(self,column,match=None):
        stmt=select(func.count()).select_from(self.model).where(*self._conditions({} if match is None else match),self._column(column).is_(None))
        if self.session.scalar(stmt): raise AssertionError('Unexpected null values')
        return self

    def assert_values(self,column,expected,*,order_by,match=None):
        if not isinstance(expected,(list,tuple)) or len(expected)>10000: raise ValueError('Invalid expected values')
        stmt=select(self._column(column)).where(*self._conditions({} if match is None else match)).order_by(self._column(order_by)).limit(len(expected)+1)
        if list(self.session.scalars(stmt))!=list(expected): raise AssertionError('Unexpected database values')
        return self

    def assert_group_counts(self,column,expected,match=None):
        if not isinstance(expected,dict) or len(expected)>10000 or any(type(v) is not int or v<1 for v in expected.values()): raise ValueError('Invalid expected groups')
        col=self._column(column)
        stmt=select(col,func.count()).where(*self._conditions({} if match is None else match)).group_by(col).limit(len(expected)+1)
        if dict(self.session.execute(stmt).all())!=expected: raise AssertionError('Unexpected group counts')
        return self

    def assert_missing_values(self,column,values,match=None):
        if not isinstance(values,(tuple,list)) or len(values)>1000 or None in values: raise ValueError('Invalid values')
        stmt=select(func.count()).select_from(self.model).where(*self._conditions({} if match is None else match),self._column(column).in_(values))
        if self.session.scalar(stmt): raise AssertionError('Unexpected database values')
        return self

    def assert_exists_once(self,match):
        return self.assert_count(1,match)

    def assert_count_between(self,minimum,maximum,match=None):
        if type(minimum) is not int or type(maximum) is not int or not 0<=minimum<=maximum: raise ValueError('Invalid count interval')
        if not minimum<=self._count({} if match is None else match)<=maximum: raise AssertionError('Database count outside interval')
        return self

    def assert_null_count(self,column,expected,match=None):
        if type(expected) is not int or expected<0: raise ValueError('Invalid count')
        stmt=select(func.count()).select_from(self.model).where(*self._conditions({} if match is None else match),self._column(column).is_(None))
        if self.session.scalar(stmt)!=expected: raise AssertionError('Unexpected null count')
        return self

    def assert_nonnull_count(self,column,expected,match=None):
        if type(expected) is not int or expected<0: raise ValueError('Invalid count')
        stmt=select(func.count()).select_from(self.model).where(*self._conditions({} if match is None else match),self._column(column).is_not(None))
        if self.session.scalar(stmt)!=expected: raise AssertionError('Unexpected nonnull count')
        return self

    def assert_all_null(self,column,match=None):
        return self.assert_nonnull_count(column,0,match)

    def assert_all_between(self,column,lower,upper,match=None):
        if lower>upper: raise ValueError('Invalid interval')
        from sqlalchemy import or_
        col=self._column(column)
        stmt=select(func.count()).select_from(self.model).where(*self._conditions({} if match is None else match),or_(col.is_(None),col<lower,col>upper))
        if self.session.scalar(stmt): raise AssertionError('Values outside interval')
        return self

    def assert_has_values(self,column,values,match=None):
        if not isinstance(values,(list,tuple)) or len(values)>1000: raise ValueError('Invalid values')
        col=self._column(column);conditions=self._conditions({} if match is None else match)
        for value in values:
            if not self.session.scalar(select(func.count()).select_from(self.model).where(*conditions,col==value)): raise AssertionError('Missing expected value')
        return self

    def assert_distinct_values(self,column,values,match=None):
        if not isinstance(values,(list,tuple)) or len(values)>1000: raise ValueError('Invalid expected values')
        stmt=select(self._column(column)).where(*self._conditions({} if match is None else match)).distinct().limit(len(values)+1)
        if set(self.session.scalars(stmt))!=set(values): raise AssertionError('Unexpected distinct values')
        return self

    def assert_row(self,match,expected):
        if not isinstance(expected,Mapping) or not expected or len(expected)>100: raise ValueError('Invalid expected fields')
        stmt=select(*(self._column(k) for k in expected)).where(*self._conditions(match)).limit(2)
        rows=self.session.execute(stmt).all()
        if len(rows)!=1 or tuple(rows[0])!=tuple(expected.values()): raise AssertionError('Expected one matching row')
        return self

    def assert_composite_unique(self,columns,match=None):
        if not isinstance(columns,(list,tuple)) or not 1<=len(columns)<=100 or len(set(columns))!=len(columns): raise ValueError('Invalid column selection')
        cols=tuple(self._column(c) for c in columns)
        stmt=select(*cols).where(*self._conditions({} if match is None else match)).group_by(*cols).having(func.count()>1).limit(1)
        if self.session.execute(stmt).first() is not None: raise AssertionError('Duplicate composite values')
        return self

    def assert_sum_between(self,column,minimum,maximum,match=None):
        if minimum>maximum:raise ValueError("Invalid interval")
        value=self.session.scalar(select(func.sum(self._column(column))).where(
            *self._conditions({} if match is None else match)))
        if value is None or not minimum<=value<=maximum:raise AssertionError("Sum outside interval")
        return self

    def assert_any_null(self,column,match=None):
        stmt=select(func.count()).select_from(self.model).where(
            *self._conditions({} if match is None else match),self._column(column).is_(None))
        if not self.session.scalar(stmt):raise AssertionError("Expected null value")
        return self

    def assert_count_where_in(self,column,values,expected,match=None):
        if type(expected) is not int or expected<0 or not isinstance(values,(tuple,list)) or len(values)>1000 or None in values:
            raise ValueError("Invalid count contract")
        stmt=select(func.count()).select_from(self.model).where(
            *self._conditions({} if match is None else match),self._column(column).in_(values))
        if self.session.scalar(stmt)!=expected:raise AssertionError("Unexpected matching count")
        return self

    def assert_all_in(self,column,values,match=None):
        from sqlalchemy import or_
        if not isinstance(values,(tuple,list)) or len(values)>1000 or None in values:
            raise ValueError("Invalid allowed values")
        col=self._column(column)
        stmt=select(func.count()).select_from(self.model).where(
            *self._conditions({} if match is None else match),or_(col.is_(None),col.not_in(values)))
        if self.session.scalar(stmt):raise AssertionError("Unexpected value outside selection")
        return self

    def assert_group_sums(self,group,column,expected,match=None):
        if not isinstance(expected,dict) or len(expected)>10000:raise ValueError("Invalid group contract")
        key=self._column(group)
        stmt=select(key,func.sum(self._column(column))).where(
            *self._conditions({} if match is None else match)).group_by(key).limit(len(expected)+1)
        if dict(self.session.execute(stmt).all())!=expected:raise AssertionError("Unexpected group sums")
        return self

    def assert_group_distinct_counts(self,group,column,expected,match=None):
        if not isinstance(expected,dict) or len(expected)>10000 or any(
            type(v) is not int or v<0 for v in expected.values()):raise ValueError("Invalid group contract")
        key=self._column(group)
        stmt=select(key,func.count(self._column(column).distinct())).where(
            *self._conditions({} if match is None else match)).group_by(key).limit(len(expected)+1)
        if dict(self.session.execute(stmt).all())!=expected:raise AssertionError("Unexpected group distinct counts")
        return self

    def assert_columns_equal(self,left,right,match=None):
        a,b=self._column(left),self._column(right)
        stmt=select(func.count()).select_from(self.model).where(
            *self._conditions({} if match is None else match),a.is_distinct_from(b))
        if self.session.scalar(stmt):raise AssertionError("Unequal column values")
        return self

    def assert_columns_different(self,left,right,match=None):
        a,b=self._column(left),self._column(right)
        stmt=select(func.count()).select_from(self.model).where(
            *self._conditions({} if match is None else match),a.is_not_distinct_from(b))
        if self.session.scalar(stmt):raise AssertionError("Equal column values")
        return self

    def assert_no_orphans(self,column,parent_model,parent_column,match=None,*,allow_null=True):
        from sqlalchemy import exists,or_,and_
        from sqlalchemy.orm import aliased
        if type(allow_null) is not bool:raise ValueError("Invalid null policy")
        mapper=inspect(parent_model)
        if mapper.persist_selectable is not mapper.local_table or parent_column not in mapper.column_attrs:
            raise ValueError("Invalid parent column")
        parent=aliased(parent_model)
        col=self._column(column)
        absent=~exists(select(1).select_from(parent).where(getattr(parent,parent_column)==col))
        condition=and_(col.is_not(None),absent) if allow_null else or_(col.is_(None),absent)
        stmt=select(func.count()).select_from(self.model).where(
            *self._conditions({} if match is None else match),condition)
        if self.session.scalar(stmt):raise AssertionError("Orphaned database row")
        return self

    def assert_active_count(self,expected,match=None):
        if type(expected) is not int or expected<0:raise ValueError("Invalid row count")
        match={} if match is None else match
        if not isinstance(match,Mapping) or "deleted_at" in match:raise ValueError("Reserved lifecycle field")
        stmt=select(func.count()).select_from(self.model).where(
            *self._conditions(match),self._column("deleted_at").is_(None))
        if self.session.scalar(stmt)!=expected:raise AssertionError("Unexpected active count")
        return self
