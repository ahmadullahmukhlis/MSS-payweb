from unittest.mock import Mock
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.orm_tools import upsert
import pytest

class Upsert1341(Model):
    __tablename__="upsert_1341"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_invalid_update_selection_is_rejected_before_db_access():
    session=Mock()
    for fields in ("name",[["name"]],["name"]*501):
        with pytest.raises(ValueError):upsert(session,Upsert1341,[{"id":1,"name":"A"}],update_fields=fields)
    assert session.mock_calls==[]
