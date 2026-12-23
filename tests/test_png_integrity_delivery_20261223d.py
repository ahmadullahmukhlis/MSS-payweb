import pytest,struct,zlib
from pyweb import ai_image_generation as m
def chunk(kind,data):
    return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
@pytest.fixture
def png():
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0\0\0\0'))+chunk(b'IEND',b'')

def test_png_chunks(png):
    assert [k for k,_ in m.png_chunks(png)]==[b'IHDR',b'IDAT',b'IEND']

def test_png_dimensions(png):
    assert m.png_dimensions(png)==(1,1)

def test_png_require_size(png):
    with pytest.raises(ValueError):m.png_require_size(png,2,1)

def test_png_digest(png):
    assert len(m.png_digest(png))==64

def test_png_verify(png):
    assert m.png_verify(png,m.png_digest(png))

def test_png_inventory(png):
    assert m.png_inventory(png)['IDAT']==1

def test_png_report(png):
    assert m.png_report(png)['width']==1

def test_png_response(png):
    assert m.png_response(png,filename='image.png').body==png

def test_generate_verified_png(png):
    with pytest.raises(TypeError):m.generate_verified_png(None,'hello',model='image')

def test_generate_png_response(png):
    with pytest.raises(TypeError):m.generate_png_response(None,'hello',model='image')
