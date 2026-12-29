import pytest
from sqlalchemy import text
from pyweb.database import Database


def test_parameter_batches_validate_all_rows_before_transaction():
    for rows in ([{"id":1},{"other":2}],[{1:2}],[{"":2}],[{"id":1},{"id":2,"extra":3}]):
        with pytest.raises(ValueError,match="Inconsistent parameter batch"):
            Database.execute_many(object(),None,rows)


def test_parameter_batch_executes_uniform_rows():
    db=Database("sqlite://")
    try:
        db.execute(text("CREATE TABLE records (id INTEGER)"))
        assert db.execute_many(text("INSERT INTO records VALUES (:id)"),[{"id":1},{"id":2}])==2
        assert db.scalar(text("SELECT SUM(id) FROM records"))==3
    finally:
        db.dispose()
