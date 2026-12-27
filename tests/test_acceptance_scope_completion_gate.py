import importlib.util
import json
from pathlib import Path

spec=importlib.util.spec_from_file_location("parity_acceptance",Path(__file__).resolve().parents[1]/"scripts/parity_acceptance.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

def test_status_filter_cannot_hide_remaining(tmp_path,capsys):
    base={"group":"core-http","kind":"core","criterion":"HTTP","evidence":"test"}
    ledger={"schema_version":1,"target":"Laravel","items":[dict(base,id="core-http.a",status="verified",verification={"commit":"a"*40,"run":"https://github.com/a/b/actions/runs/1","checks":"test"}),dict(base,id="core-http.b",status="gap")]}
    path=tmp_path/"ledger.json"
    path.write_text(json.dumps(ledger))
    assert module.main(["--inventory",str(path),"--status","verified","--require-complete"])==1
    assert json.loads(capsys.readouterr().out)["completion_gate"]["remaining_acceptance"]==1
    assert module.main(["--inventory",str(path),"--id","core-http.a","--require-complete"])==0
