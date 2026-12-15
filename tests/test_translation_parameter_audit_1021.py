from pyweb.localization import Translator

def test_parameter_mismatch_report(tmp_path):
    (tmp_path/"en.json").write_text('{"hello":"Hello :name","bye":"Bye :name","missing":"Value :x"}')
    (tmp_path/"ps.json").write_text('{"hello":"Hello :other","bye":"Bye :name :name"}')
    t=Translator(tmp_path)
    assert t.parameter_mismatches("ps")=={"hello":{"missing":["name"],"extra":["other"]}}
