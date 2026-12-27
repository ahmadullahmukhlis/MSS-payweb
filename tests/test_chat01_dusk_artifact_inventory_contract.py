import pytest
from pyweb.dusk_artifacts import artifact_inventory,artifact_report,retention_candidates,read_console_types,remove_artifacts

def test_scan_budget(tmp_path):
    for n in ("a","b"): (tmp_path/n).touch()
    with pytest.raises(ValueError):
        artifact_inventory(tmp_path,scan_limit=1)
    with pytest.raises(ValueError):
        artifact_report(tmp_path,scan_limit=1)
    with pytest.raises(ValueError):
        retention_candidates(tmp_path,before=1,scan_limit=1)

def test_duplicate_json(tmp_path):
    name="browser-"+"a"*16+".json"
    (tmp_path/name).write_text('{"console_types":[],"console_types":[]}')
    with pytest.raises(ValueError):
        read_console_types(tmp_path,name)

def test_invalid_removal(tmp_path):
    with pytest.raises(ValueError):
        remove_artifacts(tmp_path,[[]],confirm=True)
