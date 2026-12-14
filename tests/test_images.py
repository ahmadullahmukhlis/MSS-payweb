from io import BytesIO
import pytest
from pyweb.images import convert

def test_invalid_parameters():
    with pytest.raises(ValueError): convert(b"x",size=(0,10))
    with pytest.raises(ValueError): convert(b"x",size=(10,10),format="SVG")

def test_thumbnail_crop_and_metadata_removal():
    Image=pytest.importorskip("PIL.Image")
    Png=pytest.importorskip("PIL.PngImagePlugin")
    buf=BytesIO()
    info=Png.PngInfo()
    info.add_text("private","secret")
    Image.new("RGBA",(200,100),(255,0,0,100)).save(buf,format="PNG",pnginfo=info)
    with Image.open(BytesIO(convert(buf.getvalue(),size=(50,50),format="PNG"))) as result:
        assert result.size==(50,25)
        assert "private" not in result.info
    with Image.open(BytesIO(convert(buf.getvalue(),size=(50,50),mode="cover",format="JPEG"))) as result:
        assert result.size==(50,50) and result.mode=="RGB"
    with pytest.raises(ValueError): convert(b"not an image",size=(10,10))
