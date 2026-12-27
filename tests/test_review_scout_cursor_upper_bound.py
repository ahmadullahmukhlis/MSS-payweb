import pytest
from unittest.mock import Mock
from pyweb.scout_import import ModelImport

def test_invalid_resume_cursor():
    service=object.__new__(ModelImport)
    service.batch=Mock(return_value={"count":1,"task":None,"next_after":2**63})
    with pytest.raises(RuntimeError):service.run("actor",max_batches=1)
