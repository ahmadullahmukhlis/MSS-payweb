import pytest
from pyweb.stringable import Stringable

def test_start_finish_and_immutability():
    original=Stringable("////path////")
    assert original.start("/").finish("/").value=="/path/"
    assert original.value=="////path////"

def test_first_character_case():
    assert Stringable("élan").ucfirst().value=="Élan"
    assert Stringable("ÉLAN").lcfirst().value=="éLAN"
    assert Stringable("").ucfirst().value==""

def test_last_delimiter_pair():
    assert Stringable("[one][two]").between_last("[","]").value=="two"
    assert Stringable("missing").between_last("[","]").value==""

def test_split_lines_returns_fluent_values():
    rows=Stringable("a\r\nb\n").split_lines(keepends=True)
    assert [v.value for v in rows]==["a\r\n","b\n"]
    assert Stringable("").split_lines().all()==[]
    with pytest.raises(TypeError):Stringable("x").split_lines(keepends=1)

def test_common_affixes():
    assert Stringable("payment").common_prefix(Stringable("payroll"),"payer").value=="pay"
    assert Stringable("payment").common_suffix("shipment").value=="ment"
    assert Stringable("a").common_suffix("b").value==""
    with pytest.raises(TypeError):Stringable("a").common_suffix(1)

def test_unicode_comparison_and_diacritics():
    assert Stringable("Straße").casefold_equals("STRASSE")
    assert Stringable("É").casefold_equals("e\u0301")
    assert not Stringable("a").casefold_equals("b")
    assert Stringable("Crème brûlée").strip_diacritics().value=="Creme brulee"
    with pytest.raises(TypeError):Stringable("a").casefold_equals(None)
