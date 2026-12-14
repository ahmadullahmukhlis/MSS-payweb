from sqlalchemy import ForeignKeyConstraint,UniqueConstraint,CheckConstraint
def unnamed_constraints(metadata):
    return sorted((table.fullname,type(c).__name__) for table in metadata.tables.values() for c in table.constraints if isinstance(c,(ForeignKeyConstraint,UniqueConstraint,CheckConstraint)) and not c.name)
