"""Composite trusted image overlays over bounded still images."""
from dataclasses import dataclass
from io import BytesIO

from .images import image_open_checked,image_encode_clean


@dataclass(frozen=True)
class Overlay:
    data:bytes
    anchor:str="bottom-right"
    opacity:int=100
    margin:int=0
    max_width:int|None=None


_ANCHORS={"top-left":(0,0),"top-center":(1,0),"top-right":(2,0),
          "center-left":(0,1),"center":(1,1),"center-right":(2,1),
          "bottom-left":(0,2),"bottom-center":(1,2),"bottom-right":(2,2)}


def composite(data,overlays,*,format="PNG",quality=85,max_input_bytes=16777216,
              max_pixels=24000000,max_output_bytes=16777216):
    """Apply overlays in order; reject clipping and preserve base dimensions.

    Existing image admission rejects animated and oversized inputs.
    Output is freshly encoded without source metadata.
    """
    from PIL import Image,ImageOps
    for value,upper in ((max_input_bytes,67108864),(max_pixels,64000000),
                        (max_output_bytes,16777216)):
        if type(value) is not int or not 1<=value<=upper:
            raise ValueError("Invalid composite budget")
    if (not isinstance(overlays,(list,tuple)) or not 1<=len(overlays)<=16
            or type(data) is not bytes):
        raise ValueError("Invalid composite inputs")
    total=len(data)
    for item in overlays:
        if (not isinstance(item,Overlay) or type(item.data) is not bytes
                or not isinstance(item.anchor,str) or item.anchor not in _ANCHORS
                or type(item.opacity) is not int or not 0<=item.opacity<=100
                or type(item.margin) is not int or not 0<=item.margin<=4096
                or item.max_width is not None and
                   (type(item.max_width) is not int or not 1<=item.max_width<=4096)):
            raise ValueError("Invalid overlay")
        total+=len(item.data)
        if total>max_input_bytes:
            raise ValueError("Composite input byte budget exceeded")
    with image_open_checked(data) as base:
        pixels=base.width*base.height
        if pixels>max_pixels:
            raise ValueError("Composite pixel budget exceeded")
        for item in overlays:
            with image_open_checked(item.data) as overlay:
                pixels+=overlay.width*overlay.height
                if pixels>max_pixels:
                    raise ValueError("Composite pixel budget exceeded")
                available=(base.width-2*item.margin,base.height-2*item.margin)
                if min(available)<1:
                    raise ValueError("Overlay margin exceeds canvas")
                if item.max_width is not None:
                    overlay.thumbnail((min(item.max_width,available[0]),available[1]),
                                      Image.Resampling.LANCZOS)
                if overlay.width>available[0] or overlay.height>available[1]:
                    raise ValueError("Overlay exceeds canvas")
                x_align,y_align=_ANCHORS[item.anchor]
                x=item.margin+(available[0]-overlay.width)*x_align//2
                y=item.margin+(available[1]-overlay.height)*y_align//2
                if item.opacity!=100:
                    with overlay.getchannel("A") as alpha:
                        with alpha.point([round(i*item.opacity/100) for i in range(256)]) as scaled:
                            overlay.putalpha(scaled)
                base.alpha_composite(overlay,(x,y))
        result=image_encode_clean(base,format=format,quality=quality)
        if len(result)>max_output_bytes:
            raise ValueError("Composite output budget exceeded")
        return result
