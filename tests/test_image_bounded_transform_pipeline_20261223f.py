import pytest
from io import BytesIO
from PIL import Image
from pyweb import images as m
def source():
    out=BytesIO();Image.new('RGBA',(12,8),'red').save(out,format='PNG');return out.getvalue()

def test_image_open_checked():
    assert m.image_open_checked(source()).size==(12,8)

def test_image_dimensions():
    assert m.image_dimensions(source())==(12,8)

def test_image_encode_clean():
    with m.image_open_checked(source()) as image:assert m.image_encode_clean(image,format='PNG').startswith(b'\x89PNG')

def test_image_crop():
    assert m.image_dimensions(m.image_crop(source(),(0,0,4,3)))==(4,3)

def test_image_pad():
    assert m.image_dimensions(m.image_pad(source(),(20,20)))==(20,20)

def test_image_rotate_quarter():
    assert m.image_dimensions(m.image_rotate_quarter(source(),1))==(8,12)

def test_image_flip():
    assert m.image_dimensions(m.image_flip(source()))==(12,8)

def test_image_grayscale():
    with m.image_open_checked(m.image_grayscale(source())) as im:assert len(set(im.getpixel((0,0))[:3]))==1

def test_image_thumbnail_set():
    assert set(m.image_thumbnail_set(source(),{'small':(4,4)},format='PNG'))=={'small'}

def test_image_require_aspect():
    assert m.image_require_aspect(source(),3,2)==(12,8)
