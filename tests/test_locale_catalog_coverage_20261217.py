import pytest
from pyweb import locale_formatting as m

def test_task_1():
    """Normalize locale identifiers."""
    assert m.normalized_locale("PS_AF") == "ps-af"

def test_task_2():
    """Normalize catalog maps."""
    assert m.normalized_catalogs({"PS_AF":{"x":"y"}})=={"ps-af":{"x":"y"}}

def test_task_3():
    """Merge effective fallback catalog."""
    assert m.fallback_catalog({"en":{"x":"e","z":"z"},"ps":{"x":"p"}},"ps-AF")=={"x":"p","z":"z"}

def test_task_4():
    """Find missing translation keys."""
    assert m.missing_translation_keys({"en":{"x":"e","y":"e"},"ps":{"x":"p"}},"ps")==("y",)

def test_task_5():
    """Find extra translation keys."""
    assert m.extra_translation_keys({"en":{"x":"e"},"ps":{"z":"p"}},"ps")==("z",)

def test_task_6():
    """Measure translation coverage."""
    assert m.translation_coverage({"en":{"x":"e","y":"e"},"ps":{"x":"p"}},"ps")== (1,2)

def test_task_7():
    """Extract interpolation keys."""
    assert m.interpolation_keys(":name :name :count")==("name","count")

def test_task_8():
    """Detect placeholder drift."""
    assert m.placeholder_mismatches({"en":{"x":":name"},"ps":{"x":":other"}},"ps")==("x",)

def test_task_9():
    """Require all interpolation values."""
    with pytest.raises(ValueError):
        m.render_strict("Hi :name",{})

def test_task_10():
    """Convert Arabic and Persian digits to ASCII."""
    assert m.reverse_local_digits("۱۲٣")=="123"
