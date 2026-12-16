import pytest
from pyweb.database import Database
from pyweb.orm_tools import ReadRouting

def test_read_routing_does_not_silently_ignore_index():
    db=Database("sqlite://")
    routing=ReadRouting(db)
    with pytest.raises(ValueError):
        with routing.read(replica=1):pass
    with pytest.raises(ValueError):
        with routing.read(replica=1,consistent=True):pass
    with routing.read(consistent=True) as session:
        assert session.get_bind() is db.engine
    db.engine.dispose()
