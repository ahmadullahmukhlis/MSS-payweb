from sqlalchemy import MetaData,Table,Column,Integer,CheckConstraint
from pyweb.database_model_constraint_naming_audit import unnamed_constraints
def test_names():
    m=MetaData()
    Table("items",m,Column("quantity",Integer),CheckConstraint("quantity>=0"))
    assert unnamed_constraints(m)==[("items","CheckConstraint")]
