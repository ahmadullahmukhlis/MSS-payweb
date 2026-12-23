from pyweb.strings import Str

def test_is_blank():
    assert Str.is_blank(" \t") and not Str.is_blank("x")

def test_strip_prefix():
    assert Str.strip_prefix("api.api", "api.") == "api"

def test_strip_suffix():
    assert Str.strip_suffix("a.tar.gz", ".gz") == "a.tar"

def test_between_last():
    assert Str.between_last("[a][b]", "[", "]") == "b"

def test_split_lines():
    assert Str.split_lines("a\r\nb\n", keepends=True) == ("a\r\n", "b\n")

def test_common_prefix():
    assert Str.common_prefix("api/a", "api/b") == "api/"

def test_common_suffix():
    assert Str.common_suffix("a.json", "b.json") == ".json"

def test_pad_both():
    assert Str.pad_both("x", 3, "-") == "-x-"

def test_casefold_equals():
    assert Str.casefold_equals("Straße", "STRASSE")

def test_strip_diacritics():
    assert Str.strip_diacritics("café فارسی") == "cafe فارسی"

