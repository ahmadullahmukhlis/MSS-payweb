"""Inspect SQLite generated columns and guard bulk writes against computed fields."""

from .database_sqlite_schema_snapshot import _rows, _quote

def column_modes(connection, table):
    rows = _rows(connection, "PRAGMA main.table_xinfo(" + _quote(table) + ")")
    if not rows:
        raise ValueError("Missing table or unsupported table_xinfo")
    modes = ("ordinary", "hidden", "virtual", "stored")
    return {row[1]: modes[row[6]] for row in rows}


def generated_fields(connection, table, *, stored_only=False):
    choices = {"stored"} if stored_only else {"virtual", "stored"}
    return tuple(k for k, v in column_modes(connection, table).items() if v in choices)


def insert_projection(connection, table, row):
    modes = column_modes(connection, table)
    if set(row).difference(modes):
        raise ValueError("Unknown insert column")
    return {k: row[k] for k, mode in modes.items() if mode == "ordinary" and k in row}


def require_writable(connection, table, fields):
    modes = column_modes(connection, table)
    if isinstance(fields, str):
        raise ValueError("Expected field list")
    fields = tuple(fields)
    if not fields or len(set(fields)) != len(fields) or any(modes.get(k) != "ordinary" for k in fields):
        raise ValueError("Invalid write targets")
    return fields


def mode_changes(before, after):
    return {k: (before.get(k), after.get(k)) for k in sorted(set(before).union(after))
            if before.get(k) != after.get(k)}
