import pytest
from pyweb.strings import Str
from pyweb.stringable import Stringable


@pytest.mark.parametrize("name,args,expected", [
    ("pad_left", (5, "0"), "000ab"),
    ("pad_right", (5, "."), "ab..."),
    ("pad_both", (5, "."), ".ab.."),
    ("repeat", (3,), "ababab"),
    ("chop_start", ("a",), "b"),
    ("chop_end", ("b",), "a"),
    ("substr", (-1, 1), "b"),
    ("reverse", (), "ba"),
    ("swap", ({"a": "b", "b": "a"},), "ba"),
    ("is_blank", (), False),
])
def test_string_operations(name, args, expected):
    assert getattr(Str, name)("ab", *args) == expected
    result = getattr(Stringable("ab"), name)(*args)
    assert (result.value if isinstance(result, Stringable) else result) == expected


def test_boundaries():
    assert Str.pad_both("abc", 1) == "abc"
    assert Str.repeat("", 10**30) == ""
    assert Str.chop_start("aaaa", "aa") == "aa"
    assert Str.chop_end("aaaa", "aa") == "aa"
    assert Str.substr("abc", -100, 2) == "ab"
    assert Str.swap("aaa", {"a": "X", "aa": "Y"}) == "YX"
    assert Str.is_blank("\u2003\t")
    assert not Str.is_blank("0")
    assert Str.reverse("اب") == "با"
    assert Stringable("ab").pad_left(3, "0").reverse().value == "ba0"


@pytest.mark.parametrize("action", [
    lambda: Str.pad_left("a", True),
    lambda: Str.pad_right("a", 2, ""),
    lambda: Str.pad_both("a", 1_000_001),
    lambda: Str.repeat("ab", 3, maximum=5),
    lambda: Str.repeat("a", -1),
    lambda: Str.substr("a", True),
    lambda: Str.swap("a", {"": "b"}),
])
def test_invalid_arguments(action):
    with pytest.raises(ValueError):
        action()
