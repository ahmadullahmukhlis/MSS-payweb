from pyweb.localization import Translator

def test_missing_keys_does_not_hide_missing_translations_with_fallback(tmp_path):
    (tmp_path/"en.json").write_text('{"a":"A","b":"B","c":"C"}')
    (tmp_path/"ps.json").write_text('{"a":"A","local":"local"}')
    (tmp_path/"fa.json").write_text('{"a":"A","d":"D"}')
    t=Translator(tmp_path)
    assert t.missing_keys("ps")==["b","c"]
    assert t.missing_keys("ps",reference="fa")==["d"]
    assert t.missing_keys("en")==[]
