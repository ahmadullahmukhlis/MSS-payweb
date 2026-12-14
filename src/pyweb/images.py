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
