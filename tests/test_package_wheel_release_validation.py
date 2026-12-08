from zipfile import ZipFile
from pyweb.package_wheel_release_validation import validate_wheel

def test_wheel(tmp_path):
    path=tmp_path/"example.whl"
    with ZipFile(path,"w") as w:
        w.writestr("mss_pyweb-1.dist-info/METADATA","Name: mss-pyweb\nVersion: 1\n")
        w.writestr("mss_pyweb-1.dist-info/WHEEL","Wheel-Version: 1.0")
        w.writestr("mss_pyweb-1.dist-info/RECORD","")
        w.writestr("pyweb/__init__.py","")
    assert validate_wheel(path,name="mss-pyweb",version="1",required=["pyweb/__init__.py"])["valid"]
    assert not validate_wheel(path,name="mss-pyweb",version="2")["valid"]
    assert not validate_wheel(path,name="mss-pyweb",version="1",required=["missing"])["valid"]
