from pyweb.localization import Translator

def test_exact_catalog_coverage(tmp_path):
    (tmp_path/"en.json").write_text('{"a":"A","b":"B"}')
    (tmp_path/"ps.json").write_text('{"a":"A","c":"C"}')
    t=Translator(tmp_path)
    assert t.coverage("ps")=={"expected":2,"translated":1,"missing":["b"],"extra":["c"]}
    assert t.coverage("en")=={"expected":2,"translated":2,"missing":[],"extra":[]}
