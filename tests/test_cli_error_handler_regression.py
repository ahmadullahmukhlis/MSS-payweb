import pytest
from pyweb.cli_presentation import ProfessionalParser


def parser():
    p = ProfessionalParser(prog='pyweb')
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('dev')
    p.command_table = sub
    return p


def test_runtime_error_prints_original_message(capsys):
    with pytest.raises(SystemExit) as exc:
        parser().error('Run npm install in frontend first')
    assert exc.value.code == 2
    assert 'Run npm install in frontend first' in capsys.readouterr().err


def test_unknown_command_no_regex_crash(capsys):
    with pytest.raises(SystemExit) as exc:
        parser().parse_args(['deev'])
    assert exc.value.code == 2
    assert 'deev' in capsys.readouterr().err
