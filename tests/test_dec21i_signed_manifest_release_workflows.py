from pyweb.storage_authenticated_manifest import ManifestSigner

from pyweb.storage_authenticated_manifest import signed_manifest, open_signed_manifest, encode_signed_manifest, decode_signed_manifest, rotate_manifest_signer, signed_manifest_subset, merge_signed_manifests, signed_manifest_delta, verify_manifest_storage, signed_manifest_report

def test_signed_manifest():
    s=ManifestSigner(b'a'*32,scope='release');t=ManifestSigner(b'b'*32,scope='release')
    m={'a':{'size':1,'sha256':'a'*64}}
    assert signed_manifest(s,m)['manifest']==m


def test_open_signed_manifest():
    s=ManifestSigner(b'a'*32,scope='release');t=ManifestSigner(b'b'*32,scope='release')
    m={'a':{'size':1,'sha256':'a'*64}}
    assert open_signed_manifest(s,signed_manifest(s,m))==m


def test_encode_signed_manifest():
    s=ManifestSigner(b'a'*32,scope='release');t=ManifestSigner(b'b'*32,scope='release')
    m={'a':{'size':1,'sha256':'a'*64}}
    assert isinstance(encode_signed_manifest(s,m),bytes)


def test_decode_signed_manifest():
    s=ManifestSigner(b'a'*32,scope='release');t=ManifestSigner(b'b'*32,scope='release')
    m={'a':{'size':1,'sha256':'a'*64}}
    assert decode_signed_manifest(s,encode_signed_manifest(s,m))==m


def test_rotate_manifest_signer():
    s=ManifestSigner(b'a'*32,scope='release');t=ManifestSigner(b'b'*32,scope='release')
    m={'a':{'size':1,'sha256':'a'*64}}
    assert open_signed_manifest(t,rotate_manifest_signer(s,t,signed_manifest(s,m)))==m


def test_signed_manifest_subset():
    s=ManifestSigner(b'a'*32,scope='release');t=ManifestSigner(b'b'*32,scope='release')
    m={'a':{'size':1,'sha256':'a'*64}}
    assert open_signed_manifest(s,signed_manifest_subset(s,signed_manifest(s,m),[]))=={}


def test_merge_signed_manifests():
    s=ManifestSigner(b'a'*32,scope='release');t=ManifestSigner(b'b'*32,scope='release')
    m={'a':{'size':1,'sha256':'a'*64}}
    assert open_signed_manifest(s,merge_signed_manifests(s,signed_manifest(s,m),signed_manifest(s,{})))==m


def test_signed_manifest_delta():
    s=ManifestSigner(b'a'*32,scope='release');t=ManifestSigner(b'b'*32,scope='release')
    m={'a':{'size':1,'sha256':'a'*64}}
    assert signed_manifest_delta(s,signed_manifest(s,{}),signed_manifest(s,m))['added']==('a',)


def test_verify_manifest_storage():
    s=ManifestSigner(b'a'*32,scope='release');t=ManifestSigner(b'b'*32,scope='release')
    m={'a':{'size':1,'sha256':'a'*64}}
    assert verify_manifest_storage(s,object(),signed_manifest(s,{}))


def test_signed_manifest_report():
    s=ManifestSigner(b'a'*32,scope='release');t=ManifestSigner(b'b'*32,scope='release')
    m={'a':{'size':1,'sha256':'a'*64}}
    assert signed_manifest_report(s,signed_manifest(s,m))['bytes']==1
