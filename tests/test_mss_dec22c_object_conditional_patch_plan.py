from pyweb import storage_object_version_condition as m
import io,threading,pytest
class Disk:
    def __init__(self):self.data={'a':b'abcdef'}
    def open_read(self,k):return io.BytesIO(self.data[k])
    def put(self,k,v):self.data[k]=v
patches=[(0,b'AB'),(4,b'EF')]

def test_validate_patches():
    assert m.validate_patches(patches,size=6)==tuple(patches)

def test_apply_patches():
    assert m.apply_patches(b'abcdef',patches)==b'ABcdEF'

def test_patch_manifest():
    assert m.patch_manifest(patches,size=6)[0]['bytes']==2

def test_patch_manifest_digest():
    assert len(m.patch_manifest_digest(patches,size=6))==64

def test_patch_require_manifest():
    assert m.patch_require_manifest(patches,m.patch_manifest_digest(patches,size=6),size=6)==tuple(patches)

def test_patch_preview():
    assert m.patch_preview(b'abcdef',patches)['changed_bytes']==4

def test_conditional_patch_many():
    assert m.conditional_patch_many(Disk(),'a',patches,m.object_version_token(b'abcdef'),lock=threading.Lock())['applied']

def test_conditional_patch_verified():
    assert m.conditional_patch_verified(Disk(),'a',patches,m.object_version_token(b'abcdef'),m.patch_manifest_digest(patches,size=6),lock=threading.Lock())['applied']

def test_conditional_patch_authorized():
    assert m.conditional_patch_authorized(Disk(),'a',patches,m.object_version_token(b'abcdef'),actor=1,authorize=lambda *v:True,lock=threading.Lock())['applied']

def test_patch_inverse():
    assert m.apply_patches(m.apply_patches(b'abcdef',patches),m.patch_inverse(b'abcdef',patches))==b'abcdef'

