from pyweb.database_transactions import execute_scalar_or_none,execute_first,execute_exists,execute_count,execute_bounded_rows,execute_row_batches,run_transaction,run_nested,require_transaction,execute_scalar_list

def test_execute_scalar_or_none():
    from pyweb.database import Database
    from sqlalchemy import text, select, literal
    db=Database("sqlite://")
    with db.transaction() as s:
        assert execute_scalar_or_none(s,select(literal(7)))==7

def test_execute_first():
    from pyweb.database import Database
    from sqlalchemy import text, select, literal
    db=Database("sqlite://")
    with db.transaction() as s:
        assert execute_first(s,text('SELECT 2 AS n'))=={'n':2}

def test_execute_exists():
    from pyweb.database import Database
    from sqlalchemy import text, select, literal
    db=Database("sqlite://")
    with db.transaction() as s:
        assert execute_exists(s,text('SELECT 1'))

def test_execute_count():
    from pyweb.database import Database
    from sqlalchemy import text, select, literal
    db=Database("sqlite://")
    with db.transaction() as s:
        assert execute_count(s,select(literal(1)))==1

def test_execute_bounded_rows():
    from pyweb.database import Database
    from sqlalchemy import text, select, literal
    db=Database("sqlite://")
    with db.transaction() as s:
        assert execute_bounded_rows(s,text('SELECT 1 AS n UNION ALL SELECT 2'),1)==[{'n':1}]

def test_execute_row_batches():
    from pyweb.database import Database
    from sqlalchemy import text, select, literal
    db=Database("sqlite://")
    with db.transaction() as s:
        assert list(execute_row_batches(s,text('SELECT 1 AS n UNION ALL SELECT 2'),1))==[[{'n':1}],[{'n':2}]]

def test_run_transaction():
    from pyweb.database import Database
    from sqlalchemy import text, select, literal
    db=Database("sqlite://")
    with db.transaction() as s:
        assert run_transaction(Database('sqlite://'),lambda x:x.execute(text('SELECT 3')).scalar())==3

def test_run_nested():
    from pyweb.database import Database
    from sqlalchemy import text, select, literal
    db=Database("sqlite://")
    with db.transaction() as s:
        assert run_nested(s,lambda x:x.execute(text('SELECT 4')).scalar())==4

def test_require_transaction():
    from pyweb.database import Database
    from sqlalchemy import text, select, literal
    db=Database("sqlite://")
    with db.transaction() as s:
        assert require_transaction(s) is s

def test_execute_scalar_list():
    from pyweb.database import Database
    from sqlalchemy import text, select, literal
    db=Database("sqlite://")
    with db.transaction() as s:
        assert execute_scalar_list(s,text('SELECT 1 UNION ALL SELECT 2'))==[1,2]
