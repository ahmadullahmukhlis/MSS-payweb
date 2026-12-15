from pyweb.localization import Translator

def test_available_locales(tmp_path):
    for filename in ("en.json","ps.json","fa-af.json","EN.json","bad!.json","readme.txt"):
        (tmp_path/filename).write_text("{}")
    (tmp_path/"de.json").mkdir()
    assert Translator(tmp_path).available_locales()==["en","fa-af","ps"]
