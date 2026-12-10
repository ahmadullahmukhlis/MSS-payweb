import pytest
from pyweb.deployment_config_file_size_contract import load_config
def test_config(tmp_path):
    path=tmp_path/"config.json"
    path.write_text('{"debug":false}')
    assert load_config(path,required=["debug"])=={"debug":False}
    with pytest.raises(ValueError):load_config(path,max_bytes=2)
    path.write_text('{"debug":true,"debug":false}')
    with pytest.raises(ValueError):load_config(path)
