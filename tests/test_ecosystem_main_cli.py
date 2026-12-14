import pytest
from pyweb.cli import main
def test_primary_ecosystem_help_and_echo(tmp_path,capsys):
    with pytest.raises(SystemExit) as exc:main(["ecosystem","--help"])
    assert exc.value.code==0
    assert "echo:install" in capsys.readouterr().out
    assert main(["ecosystem","echo:install",str(tmp_path)])==0
    assert (tmp_path/"echo.mjs").is_file()
