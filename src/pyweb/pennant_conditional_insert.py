"""Primary-key conditional insertion for the Pennant assignment tables.

MySQL uses a plain insert and handles only numeric duplicate-key errors.
INSERT IGNORE is deliberately avoided because it can hide unrelated errors.
The caller must roll back its entire plan if this function returns False.
"""
from sqlalchemy import insert
from sqlalchemy.exc import IntegrityError


def mysql_duplicate(error):
    if not isinstance(error,IntegrityError) or error.connection_invalidated:
        return False
    original=error.orig
    number=getattr(original,"errno",None)
    if number is None:
        args=getattr(original,"args",())
        number=args[0] if args else None
    return type(number) is int and number==1062


def insert_absent(session,model,values):
    table=model.__table__
    dialect=session.get_bind(mapper=model).dialect.name
    if dialect=="sqlite":
        from sqlalchemy.dialects.sqlite import insert as statement
    elif dialect=="postgresql":
        from sqlalchemy.dialects.postgresql import insert as statement
    elif dialect in ("mysql","mariadb"):
        try:
            with session.begin_nested():
                result=session.execute(insert(table).values(**values))
                if result.rowcount!=1:raise RuntimeError("Unexpected assignment insert outcome")
        except IntegrityError as exc:
            if mysql_duplicate(exc):return False
            raise
        return True
    else:raise NotImplementedError("Unsupported conditional assignment database")
    stmt=statement(table).values(**values).on_conflict_do_nothing(
        index_elements=list(table.primary_key.columns))
    return session.execute(stmt).rowcount==1
