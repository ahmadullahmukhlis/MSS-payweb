"""Audit composite child keys, missing lookup indexes, unsafe SET NULL actions, orphan records and enforcement."""

from .database_sqlite_schema_snapshot import _rows, _quote

def relationships(connection, table):
    grouped = {}
    for row in _rows(connection, "PRAGMA main.foreign_key_list(" + _quote(table) + ")"):
        grouped.setdefault(row[0], []).append(row)
    return [{"parent": rows[0][2], "fields": tuple(r[3] for r in sorted(rows)),
             "references": tuple(r[4] for r in sorted(rows)),
             "actions": rows[0][5:7]} for rows in grouped.values()]


def unindexed_children(connection, table):
    indexes = _rows(connection, "PRAGMA main.index_list(" + _quote(table) + ")")
    keys = [tuple(r[2] for r in _rows(connection, "PRAGMA main.index_info(" + _quote(i[1]) + ")"))
            for i in indexes if not i[4]]
    return [r for r in relationships(connection, table)
            if not any(k[:len(r["fields"])] == r["fields"] for k in keys)]


def null_action_conflicts(connection, table):
    required = {r[1] for r in _rows(connection, "PRAGMA main.table_info(" + _quote(table) + ")") if r[3]}
    return [r for r in relationships(connection, table)
            if "SET NULL" in r["actions"] and required.intersection(r["fields"])]


def violations(connection, table, *, limit=100):
    if type(limit) is not int or not 1 <= limit <= 10000:
        raise ValueError("Invalid violation budget")
    rows = _rows(connection, "SELECT * FROM pragma_foreign_key_check(?, 'main') LIMIT ?", (table, limit + 1))
    if len(rows) > limit:
        raise ValueError("Too many violations")
    return rows


def require_enforced(connection, table):
    if _rows(connection, "PRAGMA foreign_keys") != [(1,)] or violations(connection, table):
        raise ValueError("Foreign keys disabled or violated")
    return relationships(connection, table)
