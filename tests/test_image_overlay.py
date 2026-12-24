from io import BytesIO
import pytest
from PIL import Image,PngImagePlugin
from pyweb.image_overlay import Overlay,composite


def png(size,color,metadata=False):
    with Image.new("RGBA",size,color) as image:
        buffer=BytesIO()
        info=PngImagePlugin.PngInfo()
        if metadata:
            info.add_text("private","metadata")
        image.save(buffer,format="PNG",pnginfo=info)
        return buffer.getvalue()


def test_anchor_opacity_and_metadata():
    base=png((10,10),(255,255,255,255),True)
    mark=png((2,2),(0,0,0,255))
    result=composite(base,[Overlay(mark,margin=1,opacity=50)])
    with Image.open(BytesIO(result)) as image:
        assert image.size==(10,10)
        assert image.getpixel((7,7))==(127,127,127,255)
        assert image.getpixel((9,9))==(255,255,255,255)
        assert "private" not in image.info


def test_order_and_resize():
    base=png((10,10),(255,255,255,255))
    red=png((20,20),(255,0,0,255))
    blue=png((2,2),(0,0,255,255))
    result=composite(base,[Overlay(red,"top-left",max_width=4),Overlay(blue,"top-left")])
    with Image.open(BytesIO(result)) as image:
        assert image.getpixel((0,0))==(0,0,255,255)
        assert image.getpixel((3,3))==(255,0,0,255)
        assert image.getpixel((4,4))==(255,255,255,255)


@pytest.mark.parametrize("options",[{"max_input_bytes":1},{"max_pixels":100},{"max_output_bytes":1}])
def test_budgets(options):
    base=png((10,10),(255,255,255,255))
    with pytest.raises(ValueError):
        composite(base,[Overlay(png((2,2),(0,0,0,255)))],**options)


def test_invalid_and_clipping():
    base=png((10,10),(255,255,255,255))
    with pytest.raises(ValueError):
        composite(base,[Overlay(png((20,20),(0,0,0,255)))])
    with pytest.raises(ValueError):
        composite(base,[Overlay(b"not image")])
    with pytest.raises(ValueError):
        composite(base,[Overlay(base,opacity=101)])
