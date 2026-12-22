import argparse,pytest
from pyweb.cli_shell_completion import *
def make(option="--name"):
    p=argparse.ArgumentParser();p.add_argument(option);return {"run":p}
def test_shells():assert completion_shells()==("bash","zsh","fish")
def test_names():assert completion_command_names(make())==("run",)
def test_options():assert "--name" in completion_options(make(),"run")
def test_candidates():assert completion_candidates(make(),"--n",command="run")==("--name",)
def test_document():assert "run" in completion_inventory_document(make())
def test_changes():assert completion_inventory_changes(make(),make("--other"))["options"]["run"]["removed"]==("--name",)
def test_compatible():
    with pytest.raises(ValueError):completion_require_compatible(make(),make("--other"))
def test_bundle():assert set(completion_bundle(make()))==set(completion_shells())
def test_digest():assert len(completion_bundle_digest(make()))==64
def test_validate():assert completion_validate_script("bash",make(),shell_completion("bash",make()))
