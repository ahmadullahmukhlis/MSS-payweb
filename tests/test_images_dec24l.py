from io import BytesIO
import pytest
from pyweb import images

def source():
    Image=pytest.importorskip("PIL.Image")
    png=pytest.importorskip("PIL.PngImagePlugin")
    out=BytesIO()
    metadata=png.PngInfo();metadata.add_text("private","secret")
    with Image.new("RGBA",(80,40),(255,0,0,80)) as original:
        original.save(out,format="PNG",pnginfo=metadata)
    return out.getvalue()

def test_single_decode_independent_variants(monkeypatch):
    raw=source()
    original=images.image_open_checked
    calls=[]
    def counted(data):
        calls.append(1)
        return original(data)
    monkeypatch.setattr(images,"image_open_checked",counted)
    variants=images.image_thumbnail_set(raw,{"small":(10,10),"large":(40,40)},format="PNG")
    assert calls==[1]
    from PIL import Image
    for name,size in (("small",(10,5)),("large",(40,20))):
        with Image.open(BytesIO(variants[name])) as value:
            assert value.size==size and value.getpixel((0,0))[3]==80
            assert "private" not in value.info

def test_cover_and_budgets():
    raw=source()
    variants=images.image_thumbnail_set(raw,{"square":(20,20)},mode="cover",format="PNG")
    assert images.image_dimensions(variants["square"])==(20,20)
    with pytest.raises(ValueError,match="pixel"):
        images.image_thumbnail_set(raw,{"a":(20,20),"b":(20,20)},mode="cover",max_output_pixels=799)
    with pytest.raises(ValueError,match="byte"):
        images.image_thumbnail_set(raw,{"a":(20,20)},max_total=1)

def test_plan_validated_before_decode(monkeypatch):
    monkeypatch.setattr(images,"image_open_checked",lambda _:pytest.fail("decoded invalid plan"))
    for sizes,options in (({"good":(20,20),"bad":(0,20)},{}),
                          ({"bad\n":(20,20)},{}),
                          ({"a":(20,20)},{"max_output_pixels":True}),
                          ({"a":(20,20)},{"mode":"invalid"})):
        with pytest.raises(ValueError):images.image_thumbnail_set(b"x",sizes,**options)
