import importlib.util
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location("parity_acceptance",Path(__file__).resolve().parents[1]/"scripts/parity_acceptance.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

@pytest.mark.parametrize("raw",[b'{"schema_version":1,"schema_version":2}',b'{"extra":NaN}',b'\xff',b' '* (4*1024*1024+1)])
def test_reject_invalid_ledger(tmp_path,raw):
    path=tmp_path/"ledger.json"
    path.write_bytes(raw)
    with pytest.raises(ValueError):module.load_inventory(path)

def test_valid_inventory():
    ledger=module.load_inventory(Path(__file__).resolve().parents[1]/"docs/PARITY-ACCEPTANCE.json")
    assert ledger["items"]
