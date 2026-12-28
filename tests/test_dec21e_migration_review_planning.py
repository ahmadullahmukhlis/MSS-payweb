from pyweb.migration_generator import MigrationGenerator

def test_table_names():
    from unittest.mock import Mock
    from sqlalchemy import MetaData,Table,Column,Integer
    m=MetaData();Table('items',m,Column('id',Integer,primary_key=True))
    g=MigrationGenerator(Mock(),m)
    g.changes=lambda:[{'operation':'AddColumnOp','table':'items','column':'name'}]
    assert g.table_names()==('items',)

def test_column_names():
    from unittest.mock import Mock
    from sqlalchemy import MetaData,Table,Column,Integer
    m=MetaData();Table('items',m,Column('id',Integer,primary_key=True))
    g=MigrationGenerator(Mock(),m)
    g.changes=lambda:[{'operation':'AddColumnOp','table':'items','column':'name'}]
    assert g.column_names('items')==('id',)

def test_index_names():
    from unittest.mock import Mock
    from sqlalchemy import MetaData,Table,Column,Integer
    m=MetaData();Table('items',m,Column('id',Integer,primary_key=True))
    g=MigrationGenerator(Mock(),m)
    g.changes=lambda:[{'operation':'AddColumnOp','table':'items','column':'name'}]
    assert g.index_names('items')==()

def test_changes_for():
    from unittest.mock import Mock
    from sqlalchemy import MetaData,Table,Column,Integer
    m=MetaData();Table('items',m,Column('id',Integer,primary_key=True))
    g=MigrationGenerator(Mock(),m)
    g.changes=lambda:[{'operation':'AddColumnOp','table':'items','column':'name'}]
    assert len(g.changes_for('items'))==1

def test_operation_counts():
    from unittest.mock import Mock
    from sqlalchemy import MetaData,Table,Column,Integer
    m=MetaData();Table('items',m,Column('id',Integer,primary_key=True))
    g=MigrationGenerator(Mock(),m)
    g.changes=lambda:[{'operation':'AddColumnOp','table':'items','column':'name'}]
    assert g.operation_counts()=={'AddColumnOp':1}

def test_affected_tables():
    from unittest.mock import Mock
    from sqlalchemy import MetaData,Table,Column,Integer
    m=MetaData();Table('items',m,Column('id',Integer,primary_key=True))
    g=MigrationGenerator(Mock(),m)
    g.changes=lambda:[{'operation':'AddColumnOp','table':'items','column':'name'}]
    assert g.affected_tables()==('items',)

def _review_generator(tmp_path):
    from sqlalchemy import MetaData,Table,Column,Integer,String
    from pyweb.database import Database
    from pyweb.migrations import Migrator
    db=Database("sqlite://")
    existing=MetaData()
    Table("items",existing,Column("id",Integer,primary_key=True))
    existing.create_all(db.engine)
    desired=MetaData()
    Table("items",desired,Column("id",Integer,primary_key=True),Column("name",String(100),nullable=True))
    return db,MigrationGenerator(Migrator(db,tmp_path),desired)

def test_destructive_changes(tmp_path):
    db,g=_review_generator(tmp_path)
    try:
        assert g.destructive_changes()==()
        g.metadata.tables["items"].c.name.nullable=False
        assert g.destructive_changes()==({"operation":"AddColumnOp","table":"items","column":"name"},)
    finally:db.dispose()

def test_review_report(tmp_path):
    db,g=_review_generator(tmp_path)
    try:
        report=g.review_report()
        assert report["requires_review"] is False
        assert report["counts"]=={"AddColumnOp":1}
        g.metadata.tables["items"].c.name.nullable=False
        assert g.review_report()["requires_review"] is True
    finally:db.dispose()

def test_schema_digest():
    from unittest.mock import Mock
    from sqlalchemy import MetaData,Table,Column,Integer
    m=MetaData();Table('items',m,Column('id',Integer,primary_key=True))
    g=MigrationGenerator(Mock(),m)
    g.changes=lambda:[{'operation':'AddColumnOp','table':'items','column':'name'}]
    assert (setattr(g,'schema_sql',lambda:'sql') or g.schema_digest())==__import__('hashlib').sha256(b'sql').hexdigest()

def test_assert_no_drift():
    from unittest.mock import Mock
    from sqlalchemy import MetaData,Table,Column,Integer
    m=MetaData();Table('items',m,Column('id',Integer,primary_key=True))
    g=MigrationGenerator(Mock(),m)
    g.changes=lambda:[{'operation':'AddColumnOp','table':'items','column':'name'}]
    assert (setattr(g,'changes',lambda:[]) or g.assert_no_drift()) is True
