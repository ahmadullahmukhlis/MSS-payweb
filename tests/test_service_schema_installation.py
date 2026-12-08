from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.service_schema_installation import install_tables,missing_tables

class ExampleServiceSchema(Model):
    __tablename__="test_explicit_service_schema"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_install():
    db=Database("sqlite://")
    assert missing_tables(db,[ExampleServiceSchema])==["test_explicit_service_schema"]
    assert install_tables(db,[ExampleServiceSchema])==["test_explicit_service_schema"]
    assert missing_tables(db,[ExampleServiceSchema])==[]
    install_tables(db,[ExampleServiceSchema])
