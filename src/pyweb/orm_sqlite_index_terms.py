"""Inspect SQLite expression indexes, sort directions, collations, covering terms and partial uniqueness."""

from .database_sqlite_schema_snapshot import _rows, _quote

def index_terms(connection, name, *, auxiliary=False):
    rows = _rows(connection, "PRAGMA main.index_xinfo(" + _quote(name) + ")")
    if not rows:
        raise ValueError("Missing index")
    return [(r[2], "desc" if r[3] else "asc", r[4], r[1], bool(r[5]))
            for r in rows if auxiliary or r[5]]


def expression_positions(connection, name):
    return tuple(i for i, term in enumerate(index_terms(connection, name)) if term[3] == -2)


def supports_order(connection, name, order):
    """Check a key prefix including collation and reverse scans, ignoring WHERE applicability."""
    terms = index_terms(connection, name)
    if not order or len(order) > len(terms):
        return False
    scans = set()
    for (col, direction, coll), (key, sort, actual, _, _) in zip(order, terms):
        if key is None or col != key or coll.lower() != actual.lower() or direction not in ("asc", "desc"):
            return False
        scans.add(direction == sort)
    return len(scans) == 1


def covers_columns(connection, name, columns):
    if isinstance(columns, str):
        raise ValueError("Expected column list")
    available = {t[0] for t in index_terms(connection, name, auxiliary=True) if t[0] is not None}
    return set(columns).issubset(available)


def unconditional_unique(connection, table):
    rows = _rows(connection, "PRAGMA main.index_list(" + _quote(table) + ")")
    return {r[1]: tuple(t[0] for t in index_terms(connection, r[1]))
            for r in rows if r[2] and not r[4] and not expression_positions(connection, r[1])}
