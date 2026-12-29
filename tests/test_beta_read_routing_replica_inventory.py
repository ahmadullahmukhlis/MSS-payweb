import pytest
from sqlalchemy import select, literal
from pyweb.database import Database
from pyweb.orm_tools import ReadRouting


def test_read_routing_validates_and_snapshots_replica_inventory():
    primary, replica = Database("sqlite://"), Database("sqlite://")
    try:
        for invalid in (None, 42, "", {}, [replica]*9, [None]):
            with pytest.raises(ValueError, match="Invalid database routing"):
                ReadRouting(primary, invalid)
        router = ReadRouting(primary, iter([replica]))
        assert router.replicas == (replica,)
        with router.read() as session:
            assert session.get_bind() is replica.engine
            assert session.scalar(select(literal(1))) == 1
        with router.read(consistent=True) as session:
            assert session.get_bind() is primary.engine
        with pytest.raises(ValueError, match="Unknown replica"):
            with router.read(replica=1):
                pass
    finally:
        primary.dispose()
        replica.dispose()
