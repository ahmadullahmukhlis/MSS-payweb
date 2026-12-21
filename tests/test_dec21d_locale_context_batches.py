from pyweb.localization import LocaleContext

def test_keys():
    from pyweb.localization import Translator
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as root:
        Path(root,'en.json').write_text('{"hello":"Hello :name","bye":"Bye"}')
        c=LocaleContext(Translator(root))
        assert c.keys()==['bye','hello']

def test_catalog():
    from pyweb.localization import Translator
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as root:
        Path(root,'en.json').write_text('{"hello":"Hello :name","bye":"Bye"}')
        c=LocaleContext(Translator(root))
        assert c.catalog()['bye']=='Bye'

def test_get_many():
    from pyweb.localization import Translator
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as root:
        Path(root,'en.json').write_text('{"hello":"Hello :name","bye":"Bye"}')
        c=LocaleContext(Translator(root))
        assert c.get_many(['bye'])=={'bye':'Bye'}

def test_get_many_exact():
    from pyweb.localization import Translator
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as root:
        Path(root,'en.json').write_text('{"hello":"Hello :name","bye":"Bye"}')
        c=LocaleContext(Translator(root))
        assert c.get_many_exact(['bye'])=={'bye':'Bye'}

def test_get_many_strict():
    from pyweb.localization import Translator
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as root:
        Path(root,'en.json').write_text('{"hello":"Hello :name","bye":"Bye"}')
        c=LocaleContext(Translator(root))
        assert c.get_many_strict(['bye'])=={'bye':'Bye'}

def test_has_many():
    from pyweb.localization import Translator
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as root:
        Path(root,'en.json').write_text('{"hello":"Hello :name","bye":"Bye"}')
        c=LocaleContext(Translator(root))
        assert c.has_many(['bye'])=={'bye':True}

def test_source_locales():
    from pyweb.localization import Translator
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as root:
        Path(root,'en.json').write_text('{"hello":"Hello :name","bye":"Bye"}')
        c=LocaleContext(Translator(root))
        assert c.source_locales(['bye'])=={'bye':'en'}

def test_parameters():
    from pyweb.localization import Translator
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as root:
        Path(root,'en.json').write_text('{"hello":"Hello :name","bye":"Bye"}')
        c=LocaleContext(Translator(root))
        assert c.parameters('hello')==['name']

def test_missing_many():
    from pyweb.localization import Translator
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as root:
        Path(root,'en.json').write_text('{"hello":"Hello :name","bye":"Bye"}')
        c=LocaleContext(Translator(root))
        assert tuple(c.missing_many(['bye','x']))==('x',)

def test_present_many():
    from pyweb.localization import Translator
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as root:
        Path(root,'en.json').write_text('{"hello":"Hello :name","bye":"Bye"}')
        c=LocaleContext(Translator(root))
        assert tuple(c.present_many(['bye','x']))==('bye',)
