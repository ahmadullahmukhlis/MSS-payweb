import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb import Database, Model, SoftDeletes


class Record(SoftDeletes, Model):
    __tablename__ = 'orm_composite_scoped_records'
    tenant: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[int] = mapped_column(primary_key=True)
    value: Mapped[int]
    __query_scopes__ = (lambda model, session: model.tenant == session.info['tenant'],)

    @classmethod
    def scope_minimum(cls, query, *, value):
        return query.filter(cls.value >= value)


def test_composite_identity_and_keyword_scope_preserve_boundaries(tmp_path):
    db = Database('sqlite:///' + str(tmp_path / 'composite.db'))
    Record.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            for tenant, number, value in [(1, 1, 10), (1, 2, 20), (2, 1, 30), (1, 3, 40)]:
                Record.create(s, tenant=tenant, number=number, value=value)
            s.info['tenant'] = 1
            Record.find(s, (1, 3)).delete(s)
        with db.transaction() as s:
            s.info['tenant'] = 1
            q = Record.query(s).order_by('number')
            assert [r.number for r in q.find_many([(1, 1), (1, 2), (2, 1), (1, 3)])] == [1, 2]
            assert [r.number for r in q.scope('minimum', value=15).find_many([(1, 1), (1, 2)])] == [2]
            assert [r.number for r in q.with_trashed().find_many([(1, 3)])] == [3]
            assert q.find_many([]) == []
            for invalid in ([(1,)], [(1, None)], [1], [(1, 1)] * 251):
                with pytest.raises(ValueError):
                    q.find_many(invalid)
    finally:
        db.engine.dispose()
