import pytest
from sqlalchemy import select,literal
from pyweb.database import Database
from pyweb.database_readonly_query_service import read_report
def test_report():
    db=Database("sqlite://")
    assert read_report(db,select(literal(1).label("value")))==[{"value":1}]
    with pytest.raises(TypeError):read_report(db,"DELETE FROM users")
