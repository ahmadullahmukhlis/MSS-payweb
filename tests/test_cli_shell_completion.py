import argparse
import shutil
import subprocess
import pytest
from pyweb.cli_shell_completion import shell_completion, option_inventory

def inventory():
    parser=argparse.ArgumentParser()
    parser.add_argument("--resource",action="store_true")
    return {"make:controller":parser}

@pytest.mark.parametrize("shell",["bash","zsh","fish"])
def test_completion_options(shell):
    result=shell_completion(shell,inventory())
    assert "make:controller" in result
    assert "resource" in result
    assert "pyweb" in result

def test_bash_syntax():
    if not shutil.which("bash"):
        pytest.skip("bash unavailable")
    subprocess.run(["bash","-n"],input=shell_completion("bash",inventory()),text=True,check=True)

def test_invalid_command():
    with pytest.raises(ValueError):
        option_inventory({"bad;echo":argparse.ArgumentParser()})

def test_cli_fish(tmp_path,monkeypatch,capsys):
    from pyweb.cli import main
    monkeypatch.chdir(tmp_path)
    assert main(["completion","fish"])==0
    assert "complete -c pyweb" in capsys.readouterr().out
