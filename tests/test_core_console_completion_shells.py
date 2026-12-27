import pytest
from itertools import repeat
from pyweb.console_operations import completion


def test_fish():
    result = completion("fish", ["queue:work","migrate"])
    assert result.splitlines() == [
        "complete -c pyweb -f -n '__fish_use_subcommand' -a 'migrate'",
        "complete -c pyweb -f -n '__fish_use_subcommand' -a 'queue:work'",
    ]


def test_powershell():
    result = completion("powershell", ["migrate"])
    assert "Register-ArgumentCompleter -Native" in result
    assert "@('migrate')" in result
    assert "StartsWith" in result


def test_bounded_iterator():
    with pytest.raises(ValueError, match="budget"):
        completion("bash", repeat("migrate"))


def test_name_validation():
    for name in (None, "x;evil", "a"*182):
        with pytest.raises(ValueError):
            completion("fish", [name])


def test_deterministic_legacy_scripts():
    assert completion("bash", ["b","a","a"]) == "complete -W 'a b' pyweb"
    assert completion("zsh", ["b","a"]) == "#compdef pyweb\n_arguments '1:command:(a b)'"
    with pytest.raises(ValueError):
        completion("bash", "abc")
