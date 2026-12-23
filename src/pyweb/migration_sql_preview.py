"""Render trusted migration Python against Alembic's offline SQL operations.

This is NOT a Python sandbox: only run application-owned migration files.
No database connection is provided to migration operations. Arbitrary Python
side effects remain possible in trusted migration code.
"""
from dataclasses import dataclass
from hashlib import sha256
from hmac import compare_digest
from itertools import islice
import re

from alembic.migration import MigrationContext
from alembic.operations import Operations


@dataclass(frozen=True)
class MigrationPreview:
    name: str
    direction: str
    dialect: str
    source_sha256: str
    sql: str


class _BudgetBuffer:
    def __init__(self, maximum):
        self.maximum = maximum
        self.size = 0
        self.parts = []

    def write(self, value):
        if not isinstance(value, str):
            raise TypeError("Expected SQL text")
        size = len(value.encode("utf-8"))
        if self.size + size > self.maximum:
            raise ValueError("SQL preview exceeds budget")
        self.parts.append(value)
        self.size += size
        return len(value)

    def flush(self):
        pass


def preview_migrations(migrator, names, *, dialect, direction="upgrade",
                       expected=None, max_files=100, max_source_bytes=1048576,
                       max_sql_bytes=1048576):
    """Compile explicit migrations in supplied order, without reading the ledger."""
    if dialect not in ("sqlite", "postgresql", "mysql"):
        raise ValueError("Unsupported SQL preview dialect")
    if direction not in ("upgrade", "downgrade"):
        raise ValueError("Invalid migration direction")
    for value, upper in ((max_files, 1000), (max_source_bytes, 10485760),
                         (max_sql_bytes, 16777216)):
        if type(value) is not int or not 1 <= value <= upper:
            raise ValueError("Invalid preview budget")
    if isinstance(names, (str, bytes)):
        raise ValueError("Expected migration name sequence")
    selected = tuple(islice(names, max_files + 1))
    if len(selected) > max_files or any(
        not isinstance(n, str) or not re.fullmatch(r"[0-9][A-Za-z0-9_.-]{0,250}\.py", n)
        for n in selected
    ) or len(set(selected)) != len(selected):
        raise ValueError("Invalid migration selection")
    if expected is not None and (
        not isinstance(expected, dict) or set(expected) != set(selected) or
        any(not isinstance(v, str) or not re.fullmatch(r"[0-9a-f]{64}", v)
            for v in expected.values())
    ):
        raise ValueError("Invalid source manifest")
    # Snapshot and verify every file before running any Python. Executing the
    # exact checked bytes avoids a second read after manifest verification.
    prepared = []
    source_size = 0
    for name in selected:
        path = migrator.migration_path(name)
        raw = migrator.migration_source(name, maximum=max_source_bytes - source_size)
        source_size += len(raw)
        digest = sha256(raw).hexdigest()
        if expected is not None and not compare_digest(expected[name], digest):
            raise ValueError("Migration source drift")
        prepared.append((name, str(path), digest, compile(raw, str(path), "exec")))
    output = []
    used = 0
    for name, path, digest, code in prepared:
        module = {"__name__": "pyweb_offline_migration_" + name[:-3], "__file__": path}
        exec(code, module)
        if any(not callable(module.get(entry)) for entry in ("upgrade", "downgrade")):
            raise ValueError("Migration requires upgrade and downgrade")
        buffer = _BudgetBuffer(max_sql_bytes - used)
        context = MigrationContext.configure(dialect_name=dialect, opts={
            "as_sql": True, "literal_binds": True, "output_buffer": buffer,
        })
        operations = Operations(context)
        from inspect import isawaitable
        result = module[direction](operations)
        if isawaitable(result):
            if callable(getattr(result, "close", None)):
                result.close()
            raise TypeError("Expected synchronous migration")
        used += buffer.size
        output.append(MigrationPreview(name, direction, dialect, digest, "".join(buffer.parts)))
    return tuple(output)


def preview_sql(migrator, names, **options):
    """Join exact generated SQL without adding unbudgeted text."""
    return "".join(row.sql for row in preview_migrations(migrator, names, **options))
