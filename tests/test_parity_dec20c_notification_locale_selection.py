from itertools import repeat
import pytest
from pyweb.notification_locale_selection import resolve_locale

def test_locale_bounds():
    assert resolve_locale("fr-CA",["en","fr"],default="en")=="fr"
    with pytest.raises(ValueError):resolve_locale(None,repeat("en"),default="en")
    with pytest.raises(ValueError):resolve_locale("en"+"-abc"*40,["en"],default="en")
