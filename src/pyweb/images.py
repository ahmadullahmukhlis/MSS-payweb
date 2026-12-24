"""Safe still-image conversion with explicit resource limits and metadata removal."""
from io import BytesIO

def convert(data,*,size,mode="contain",format="WEBP",quality=85):
    if not isinstance(data,bytes) or not 1<=len(data)<=8*1024*1024:
        raise ValueError("Invalid image input size")
    if not isinstance(size,(tuple,list)) or len(size)!=2 or any(type(n) is not int or not 1<=n<=4096 for n in size):
        raise ValueError("Invalid target size")
    if mode not in ("contain","cover") or format not in ("JPEG","PNG","WEBP") or type(quality) is not int or not 1<=quality<=95:
        raise ValueError("Invalid image options")
    from PIL import Image,ImageOps,UnidentifiedImageError
    try:
        with Image.open(BytesIO(data),formats=["JPEG","PNG","WEBP"]) as source:
            if source.width*source.height>16000000 or getattr(source,"n_frames",1)!=1:
                raise ValueError("Image pixel or frame limit exceeded")
            image=ImageOps.exif_transpose(source)
            if mode=="cover":
                image=ImageOps.fit(image,tuple(size),method=Image.Resampling.LANCZOS)
            else:
                image.thumbnail(tuple(size),Image.Resampling.LANCZOS)
            image=image.convert("RGBA")
            if format=="JPEG":
                output=Image.new("RGB",image.size,"white")
                output.paste(image,mask=image.getchannel("A"))
            else:
                output=Image.new("RGBA",image.size)
                output.paste(image)
            buffer=BytesIO()
            output.save(buffer,format=format,**({"quality":quality} if format!="PNG" else {}))
            result=buffer.getvalue()
            if len(result)>16*1024*1024: raise ValueError("Output too large")
            return result
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError) as exc:
        raise ValueError("Invalid or unsupported image") from None

def image_open_checked(data):
    from PIL import Image,ImageOps,UnidentifiedImageError
    if not isinstance(data,bytes) or not 1<=len(data)<=8*1024*1024:raise ValueError('Invalid image input')
    try:
        with Image.open(BytesIO(data),formats=['JPEG','PNG','WEBP']) as src:
            if src.width*src.height>16000000 or getattr(src,'n_frames',1)!=1:raise ValueError('Image exceeds pixel or frame budget')
            return ImageOps.exif_transpose(src).convert('RGBA')
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError) as exc:raise ValueError('Invalid image') from None

def image_dimensions(data):
    with image_open_checked(data) as im:return im.size

def image_encode_clean(image,*,format='WEBP',quality=85):
    from PIL import Image
    if not isinstance(image,Image.Image) or image.width*image.height>16000000 or format not in ('PNG','JPEG','WEBP') or type(quality) is not int or not 1<=quality<=95:raise ValueError('Invalid output')
    with image.convert('RGBA') as rgba:
        with Image.new('RGB' if format=='JPEG' else 'RGBA',rgba.size,'white' if format=='JPEG' else (0,0,0,0)) as clean:
            if format=='JPEG':clean.paste(rgba,mask=rgba.getchannel('A'))
            else:clean.paste(rgba)
            output=BytesIO();clean.save(output,format=format,**({} if format=='PNG' else {'quality':quality}));result=output.getvalue()
    if len(result)>16*1024*1024:raise ValueError('Output exceeds budget')
    return result

def image_crop(data,box,*,format='PNG',quality=85):
    with image_open_checked(data) as im:
        if not isinstance(box,(tuple,list)) or len(box)!=4 or any(type(v) is not int for v in box) or not 0<=box[0]<box[2]<=im.width or not 0<=box[1]<box[3]<=im.height:raise ValueError('Invalid crop box')
        with im.crop(tuple(box)) as cropped:return image_encode_clean(cropped,format=format,quality=quality)

def image_pad(data,size,*,background=(0,0,0,0),format='PNG',quality=85):
    from PIL import Image,ImageOps
    if not isinstance(size,(tuple,list)) or len(size)!=2 or any(type(n) is not int or not 1<=n<=4096 for n in size) or size[0]*size[1]>16000000:raise ValueError('Invalid size')
    if not isinstance(background,(tuple,list)) or len(background)!=4 or any(type(v) is not int or not 0<=v<=255 for v in background):raise ValueError('Invalid background')
    with image_open_checked(data) as im:
        with ImageOps.contain(im,tuple(size),Image.Resampling.LANCZOS) as resized, Image.new('RGBA',tuple(size),tuple(background)) as canvas:
            canvas.alpha_composite(resized,((size[0]-resized.width)//2,(size[1]-resized.height)//2));return image_encode_clean(canvas,format=format,quality=quality)

def image_rotate_quarter(data,turns,*,format='PNG',quality=85):
    from PIL import Image
    if type(turns) is not int or not -3<=turns<=3:raise ValueError('Invalid rotation')
    with image_open_checked(data) as im:
        with im.rotate(90*turns,expand=True) as result:return image_encode_clean(result,format=format,quality=quality)

def image_flip(data,*,horizontal=True,format='PNG',quality=85):
    from PIL import ImageOps
    if type(horizontal) is not bool:raise ValueError('Invalid flip')
    with image_open_checked(data) as im:
        with (ImageOps.mirror(im) if horizontal else ImageOps.flip(im)) as result:return image_encode_clean(result,format=format,quality=quality)

def image_grayscale(data,*,format='PNG',quality=85):
    from PIL import ImageOps
    with image_open_checked(data) as im:
        with ImageOps.grayscale(im).convert('RGBA') as result:
            result.putalpha(im.getchannel('A'));return image_encode_clean(result,format=format,quality=quality)

def image_thumbnail_set(data,sizes,*,format='WEBP',quality=85,max_total=16777216,
                        max_output_pixels=32000000,mode="contain"):
    """Decode once, validate the entire plan, then encode independent variants."""
    if (not isinstance(sizes,dict) or not 1<=len(sizes)<=12
            or any(not isinstance(k,str) or not k or len(k)>64 or any(ord(c)<32 or ord(c)==127 for c in k) for k in sizes)
            or type(max_total) is not int or not 1<=max_total<=67108864
            or type(max_output_pixels) is not int or not 1<=max_output_pixels<=64000000
            or mode not in ("contain","cover") or format not in ("PNG","JPEG","WEBP")
            or type(quality) is not int or not 1<=quality<=95):
        raise ValueError("Invalid thumbnail policy")
    plan={}
    for name,size in sizes.items():
        if not isinstance(size,(list,tuple)) or len(size)!=2 or any(type(n) is not int or not 1<=n<=4096 for n in size):
            raise ValueError("Invalid thumbnail dimensions")
        if mode=="cover" and size[0]*size[1]>16000000:
            raise ValueError("Thumbnail exceeds pixel budget")
        plan[name]=tuple(size)
    from PIL import Image,ImageOps
    result={}
    total=0
    pixels=0
    with image_open_checked(data) as source:
        for name,size in plan.items():
            if mode=="cover":
                variant=ImageOps.fit(source,size,method=Image.Resampling.LANCZOS)
            else:
                variant=source.copy()
            with variant:
                if mode=="contain":variant.thumbnail(size,Image.Resampling.LANCZOS)
                pixels+=variant.width*variant.height
                if pixels>max_output_pixels:raise ValueError("Thumbnail pixel budget exceeded")
                raw=image_encode_clean(variant,format=format,quality=quality)
                total+=len(raw)
                if total>max_total:raise ValueError("Thumbnail byte budget exceeded")
                result[name]=raw
    return result


def image_require_aspect(data,width,height,*,tolerance=0):
    from fractions import Fraction
    if any(type(v) is not int or not 1<=v<=4096 for v in (width,height)) or type(tolerance) is not int or not 0<=tolerance<=1000:raise ValueError('Invalid aspect ratio policy')
    w,h=image_dimensions(data)
    if abs(Fraction(w,h)-Fraction(width,height))>Fraction(tolerance,10000):raise ValueError('Aspect ratio mismatch')
    return w,h
