from pyweb.localization import *

def test_feature_1():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    tmp=TemporaryDirectory()
    d=Path(tmp.name)
    (d/'en.json').write_text('{"hi":"Hi :name"}')
    (d/'ps.json').write_text('{"hi":"سلام :name"}')
    T=Translator(d)
    P=locale_release_contract(['ps'],'en')
    assert P['locales']==('ps',)

def test_feature_2():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    tmp=TemporaryDirectory()
    d=Path(tmp.name)
    (d/'en.json').write_text('{"hi":"Hi :name"}')
    (d/'ps.json').write_text('{"hi":"سلام :name"}')
    T=Translator(d)
    P=locale_release_contract(['ps'],'en')
    assert locale_release_report(T,P)['ps']['ready']

def test_feature_3():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    tmp=TemporaryDirectory()
    d=Path(tmp.name)
    (d/'en.json').write_text('{"hi":"Hi :name"}')
    (d/'ps.json').write_text('{"hi":"سلام :name"}')
    T=Translator(d)
    P=locale_release_contract(['ps'],'en')
    assert locale_release_require(T,P)['ps']['ready']

def test_feature_4():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    tmp=TemporaryDirectory()
    d=Path(tmp.name)
    (d/'en.json').write_text('{"hi":"Hi :name"}')
    (d/'ps.json').write_text('{"hi":"سلام :name"}')
    T=Translator(d)
    P=locale_release_contract(['ps'],'en')
    assert locale_release_reload(T,P)['ps']['ready']

def test_feature_5():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    tmp=TemporaryDirectory()
    d=Path(tmp.name)
    (d/'en.json').write_text('{"hi":"Hi :name"}')
    (d/'ps.json').write_text('{"hi":"سلام :name"}')
    T=Translator(d)
    P=locale_release_contract(['ps'],'en')
    assert locale_release_missing(T,P)==()

def test_feature_6():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    tmp=TemporaryDirectory()
    d=Path(tmp.name)
    (d/'en.json').write_text('{"hi":"Hi :name"}')
    (d/'ps.json').write_text('{"hi":"سلام :name"}')
    T=Translator(d)
    P=locale_release_contract(['ps'],'en')
    assert locale_release_summary(T,P)['ready']==1

def test_feature_7():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    tmp=TemporaryDirectory()
    d=Path(tmp.name)
    (d/'en.json').write_text('{"hi":"Hi :name"}')
    (d/'ps.json').write_text('{"hi":"سلام :name"}')
    T=Translator(d)
    P=locale_release_contract(['ps'],'en')
    assert len(locale_release_digest(T,P))==64

def test_feature_8():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    tmp=TemporaryDirectory()
    d=Path(tmp.name)
    (d/'en.json').write_text('{"hi":"Hi :name"}')
    (d/'ps.json').write_text('{"hi":"سلام :name"}')
    T=Translator(d)
    P=locale_release_contract(['ps'],'en')
    assert locale_release_render(T,P,'hi',locale='ps',parameters={'name':'Ali'})=='سلام Ali'

def test_feature_9():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    tmp=TemporaryDirectory()
    d=Path(tmp.name)
    (d/'en.json').write_text('{"hi":"Hi :name"}')
    (d/'ps.json').write_text('{"hi":"سلام :name"}')
    T=Translator(d)
    P=locale_release_contract(['ps'],'en')
    assert locale_release_gate(T,P)()

def test_feature_10():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    tmp=TemporaryDirectory()
    d=Path(tmp.name)
    (d/'en.json').write_text('{"hi":"Hi :name"}')
    (d/'ps.json').write_text('{"hi":"سلام :name"}')
    T=Translator(d)
    P=locale_release_contract(['ps'],'en')
    assert locale_release_changes(P,P)['added']==()
