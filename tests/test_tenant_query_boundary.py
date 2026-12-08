import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.tenant_query_boundary import TenantAccess

class TenantExample(Model):
    __tablename__="test_tenant_access_example"
    id:Mapped[int]=mapped_column(primary_key=True)
    tenant_id:Mapped[int]=mapped_column()

def test_isolation():
    db=Database("sqlite://")
    TenantExample.__table__.create(db.engine)
    with db.transaction() as s:
        a=TenantAccess(s,TenantExample,1)
        b=TenantAccess(s,TenantExample,2)
        row=a.create()
        assert b.find(row.id) is None
        assert a.find(row.id)==row
        with pytest.raises(PermissionError):a.create(tenant_id=2)
