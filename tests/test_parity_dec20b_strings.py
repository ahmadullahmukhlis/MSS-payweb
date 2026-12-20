from pyweb.strings import Str

def test_affixes_and_last():
    assert Str.start("///api","/")=="/api"
    assert Str.finish("api///","/")=="api/"
    assert Str.before_last("a.b.c",".")=="a.b"
    assert Str.after_last("a.b.c",".")=="c"
    assert Str.after_last("abc",".")=="abc"
    assert Str.finish("abc","")=="abc"
