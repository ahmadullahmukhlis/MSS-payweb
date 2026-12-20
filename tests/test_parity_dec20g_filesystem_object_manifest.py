from pyweb.filesystem_object_manifest import ManifestEntry,manifest_report

def test_manifest_report():
    a=ManifestEntry("a",1,"a"*64)
    b=ManifestEntry("b",2,"b"*64)
    c=ManifestEntry("b",3,"c"*64)
    result=manifest_report([a,b],[a,c])
    assert result["unchanged"]==("a",)
    assert result["changed"]==("b",)
    assert result["byte_delta"]==1
