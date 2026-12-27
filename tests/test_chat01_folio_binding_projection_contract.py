import pytest
from fastapi import HTTPException
from pyweb.folio_model_binding import ModelBinding
@pytest.mark.parametrize("raw",[None,True,"x"*4097])
def test_invalid_raw(raw):
    binding=object.__new__(ModelBinding)
    with pytest.raises(HTTPException):binding(None,raw)

def test_boolean_identity():
    binding=object.__new__(ModelBinding)
    binding.parse=lambda raw:True
    with pytest.raises(HTTPException):binding(None,"true")
