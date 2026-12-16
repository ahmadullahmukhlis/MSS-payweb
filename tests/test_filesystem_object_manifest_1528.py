import pytest
from pyweb.filesystem_object_manifest import ManifestEntry,compare_manifests
def test_manifest():
    a=ManifestEntry("a",1,"a"*64)
    b=ManifestEntry("b",2,"b"*64)
    assert compare_manifests([], [a])["added"]==("a",)
    assert compare_manifests([a], [])["removed"]==("a",)
    assert compare_manifests([a],[ManifestEntry("a",2,"a"*64)])["changed"]==("a",)
    assert compare_manifests([a,b],[b,a])=={"added":(),"removed":(),"changed":()}
    with pytest.raises(ValueError): compare_manifests([a,a],[])
    with pytest.raises(ValueError): ManifestEntry("a",-1,"a"*64)
