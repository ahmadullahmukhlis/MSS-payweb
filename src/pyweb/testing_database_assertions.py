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
