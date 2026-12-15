from pyweb.localization import Translator

def test_extra_catalog_keys(tmp_path):
    (tmp_path/"en.json").write_text('{"a":"A"}')
    (tmp_path/"ps.json").write_text('{"a":"A","z":"Z","b":"B"}')
    t=Translator(tmp_path)
    assert t.extra_keys("ps")==["b","z"]
    assert t.extra_keys("en",reference="ps")==[]
    assert t.extra_keys("fa")==[]
