import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.orm_model_column_validation import validate_attributes
class ValidatedItem(Model):
    __tablename__="validated_attrs_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
def test_validation():
    assert validate_attributes(ValidatedItem,{"name":"x"},allowed=["name"],required=["name"])=={"name":"x"}
    with pytest.raises(ValueError):validate_attributes(ValidatedItem,{"name":None},allowed=["name"])
    with pytest.raises(ValueError):validate_attributes(ValidatedItem,{"id":1},allowed=["name"])
