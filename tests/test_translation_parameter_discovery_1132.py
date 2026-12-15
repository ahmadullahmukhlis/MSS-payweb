from pyweb.localization import Translator
def test_parameters_use_resolved_catalog(tmp_path):
    (tmp_path/"en.json").write_text('{"greet":"Hi :name, :name from :city"}')
    t=Translator(tmp_path)
    assert t.parameters("greet",locale="ps")==["city","name"]
    assert t.parameters("missing")==[]
