"""SQLAlchemy-backed, scoped remote option sources for shared form components."""
import re

from sqlalchemy import Boolean, Integer, String, inspect, select
from sqlalchemy import or_

from .database import Model, SoftDeletes
from .orm_tools import column, global_predicates, predicate, sync_call
from .remote_select_options import RemoteSelect, _id


class ModelOptions:
    """Use mapped scalar columns, never client-controlled SQL or field names.

    scope(actor, model, session) must return an application authorization
    predicate, and authorize(actor) must independently approve option access.
    """

    def __init__(self, db, model, *, label, scope, authorize, search_fields=None,
                 disabled=None, descending=False, **limits):
        if not isinstance(model, type) or not issubclass(model, Model):
            raise TypeError("Expected mapped model")
        if not callable(scope) or not callable(authorize) or type(descending) is not bool:
            raise ValueError("Explicit model option policy required")
        mapper = inspect(model)
        if len(mapper.primary_key) != 1:
            raise ValueError("Single primary key required")
        key = mapper.get_property_by_column(mapper.primary_key[0]).key
        self.key = column(model, key)
        kind = mapper.primary_key[0].type
        if not isinstance(kind, (Integer, String)):
            raise ValueError("Expected integer or string identity")
        self.integer = isinstance(kind, Integer)
        self.label = self._text_column(model, label)
        fields = (label,) if search_fields is None else search_fields
        if not isinstance(fields, (list, tuple)) or not 1 <= len(fields) <= 8:
            raise ValueError("Invalid search fields")
        if any(not isinstance(f, str) for f in fields) or len(set(fields)) != len(fields):
            raise ValueError("Duplicate search field")
        self.search_fields = tuple(self._text_column(model, f) for f in fields)
        self.disabled = None if disabled is None else column(model, disabled)
        if self.disabled is not None and not isinstance(self.disabled.property.columns[0].type, Boolean):
            raise ValueError("Expected boolean disabled column")
        hidden = set(getattr(model, "__hidden__", ())) | {"secret", "digest", "password_hash"}
        if hidden & ({key, label, *fields} | ({disabled} if disabled else set())):
            raise ValueError("Hidden option column")
        self.db, self.model, self.scope = db, model, scope
        self.descending = descending
        self.service = RemoteSelect(self.search, self.hydrate, lambda actor, row: row, authorize, **limits)

    @staticmethod
    def _text_column(model, name):
        value = column(model, name)
        if not isinstance(value.property.columns[0].type, String):
            raise ValueError("Expected text column")
        return value

    def _statement(self, actor, session):
        columns = [self.key, self.label]
        if self.disabled is not None:
            columns.append(self.disabled)
        stmt = select(*columns).where(
            predicate(sync_call(self.scope, actor, self.model, session)),
            *global_predicates(self.model, session),
        )
        if issubclass(self.model, SoftDeletes):
            stmt = stmt.where(self.model.deleted_at.is_(None))
        return stmt

    def _rows(self, session, stmt):
        result = []
        for row in session.execute(stmt):
            key, label = row[:2]
            disabled = row[2] if self.disabled is not None else False
            if key is None or not isinstance(label, str) or type(disabled) is not bool:
                raise ValueError("Invalid stored option")
            result.append({"id": _id(str(key)), "label": label, "disabled": disabled})
        return result

    def search(self, actor, query, offset, limit):
        with self.db.transaction() as session:
            stmt = self._statement(actor, session)
            if query:
                # autoescape treats SQL wildcard characters as literal text.
                stmt = stmt.where(or_(*(col.icontains(query, autoescape=True) for col in self.search_fields)))
            order = self.label.desc() if self.descending else self.label.asc()
            stmt = stmt.order_by(order, self.key.asc()).offset(offset).limit(limit)
            return self._rows(session, stmt)

    def _decode_id(self, value):
        value = _id(value)
        if not self.integer:
            return value
        if not re.fullmatch(r"0|[1-9][0-9]{0,18}", value):
            raise ValueError("Invalid integer option ID")
        number = int(value)
        if number > 2**63 - 1:
            raise ValueError("Integer option ID exceeds limit")
        return number

    def hydrate(self, actor, ids):
        values = tuple(self._decode_id(value) for value in ids)
        with self.db.transaction() as session:
            stmt = self._statement(actor, session).where(self.key.in_(values)).limit(len(values))
            return self._rows(session, stmt)

    def install(self, app, path, current_user):
        return self.service.install(app, path, current_user)
