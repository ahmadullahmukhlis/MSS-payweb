import json,pytest
from pyweb.frontend_public_config_contract import public_config
def test_config():
    values={"PUBLIC_NAME":"MSS","SECRET":"hidden"}
    assert json.loads(public_config(values,allowed=["PUBLIC_NAME"]))=={"PUBLIC_NAME":"MSS"}
    with pytest.raises(ValueError):public_config(values,allowed=["SECRET"])
