"""Detect unintended ORM lazy queries without logging SQL or record identities."""
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass, field

from sqlalchemy import event, inspect
from sqlalchemy.orm import RelationshipProperty, Session


class LazyLoadViolation(RuntimeError):
    pass


@dataclass
class LoadReport:
    relationship_loads: int = 0
    lazy_loads: int = 0
    eager_loads: int = 0
    column_loads: int = 0
    blocked: int = 0
    _paths: Counter = field(default_factory=Counter, repr=False)

    def snapshot(self):
        return {
            "relationship_loads": self.relationship_loads,
            "lazy_loads": self.lazy_loads,
            "eager_loads": self.eager_loads,
            "column_loads": self.column_loads,
            "blocked": self.blocked,
            "paths": dict(self._paths),
        }


def _allowed_pairs(allowed):
    if not isinstance(allowed, (tuple, list)) or len(allowed) > 100:
        raise ValueError("Invalid relationship allowlist")
    pairs = set()
    for row in allowed:
        if (not isinstance(row, (tuple, list)) or len(row) != 2
                or not isinstance(row[0], type) or not isinstance(row[1], str)):
            raise ValueError("Invalid relationship allowlist")
        model, name = row
        mapper = inspect(model, raiseerr=False)
        if mapper is None or not hasattr(mapper, "relationships") or name not in mapper.relationships:
            raise ValueError("Unknown mapped relationship")
        prop = mapper.relationships[name]
        pairs.add((prop.parent.class_, prop.key))
    return frozenset(pairs)


def _relationship(state):
    path = state.loader_strategy_path
    if path is not None:
        for part in reversed(path.path):
            if isinstance(part, RelationshipProperty):
                return part.parent.class_, part.key
    return None


@contextmanager
def guard_lazy_loads(session, *, prevent=True, allowed=(), max_lazy=100,
                     max_relationship_loads=1000, prevent_column_loads=False, max_column_loads=100000):
    """Watch a single synchronous ORM Session; nested scopes are supported.

    Observes attempted ORM executions, not identity-map hits or flush-internal
    relationship fetches. Column refresh prevention is opt-in.
    """
    if not isinstance(session, Session):
        raise TypeError("Expected synchronous Session")
    if type(prevent) is not bool or type(prevent_column_loads) is not bool:
        raise ValueError("Invalid lazy load policy")
    for value in (max_lazy, max_relationship_loads, max_column_loads):
        if type(value) is not int or not 0 <= value <= 100000:
            raise ValueError("Invalid load budget")
    allowed = _allowed_pairs(allowed)
    report = LoadReport()

    def block(message):
        report.blocked += 1
        raise LazyLoadViolation(message)

    def observe(state):
        if state.is_column_load:
            report.column_loads += 1
            if prevent_column_loads:
                block("Unexpected ORM column refresh")
            if report.column_loads > max_column_loads:
                block("ORM column-load budget exceeded")
        if not state.is_relationship_load:
            return
        report.relationship_loads += 1
        if state.lazy_loaded_from is None:
            report.eager_loads += 1
        else:
            report.lazy_loads += 1
            pair = _relationship(state)
            label = "<unknown>" if pair is None else (
                pair[0].__module__ + "." + pair[0].__qualname__ + "." + pair[1]
            )
            if label in report._paths or len(report._paths) < 1000:
                report._paths[label] += 1
            else:
                report._paths["<other>"] += 1
            if report.lazy_loads > max_lazy:
                block("ORM lazy-load budget exceeded")
            if prevent and pair not in allowed:
                block("Unexpected ORM relationship lazy load")
        if report.relationship_loads > max_relationship_loads:
            block("ORM relationship-load budget exceeded")

    event.listen(session, "do_orm_execute", observe)
    try:
        yield report
    finally:
        event.remove(session, "do_orm_execute", observe)


def guard_async_lazy_loads(session,**options):
    """Observe an AsyncSession through its synchronous event target.

    The context manager is synchronous; use it around awaited ORM operations.
    """
    from sqlalchemy.ext.asyncio import AsyncSession
    if not isinstance(session,AsyncSession):
        raise TypeError("Expected asynchronous Session")
    return guard_lazy_loads(session.sync_session,**options)
