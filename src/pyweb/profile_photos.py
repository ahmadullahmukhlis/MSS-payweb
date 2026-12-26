"""Private profile photos, normalized to a small PNG and stored transactionally."""
from io import BytesIO
import hashlib
import time
import re
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import ForeignKey, LargeBinary, String, BigInteger, delete, update
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model
from .auth import User
from .fortify import AccountRoute

MAX_UPLOAD=5*1024*1024
MAX_PIXELS=16_000_000
PHOTO_SIZE=256

class ProfilePhoto(Model):
    __tablename__="pyweb_profile_photos"
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),primary_key=True)
    image:Mapped[bytes]=mapped_column(LargeBinary,nullable=False)
    checksum:Mapped[str]=mapped_column(String(64),nullable=False)
    updated_at:Mapped[int]=mapped_column(BigInteger,nullable=False)
    __hidden__=("image",)

def normalize_photo(data, *, media_type=None):
    from PIL import Image, ImageOps, UnidentifiedImageError
    if not isinstance(data,bytes) or not 0<len(data)<=MAX_UPLOAD:
        raise ValueError("Invalid image size")
    try:
        with Image.open(BytesIO(data)) as original:
            if original.format not in ("PNG","JPEG","WEBP") or original.width*original.height>MAX_PIXELS or getattr(original,"is_animated",False):
                raise ValueError("Unsupported image")
            if media_type is not None and {"PNG":"image/png","JPEG":"image/jpeg","WEBP":"image/webp"}[original.format]!=media_type:
                raise ValueError("Image type mismatch")
            oriented=ImageOps.exif_transpose(original)
            converted=oriented.convert("RGBA")
            image=ImageOps.fit(converted,(PHOTO_SIZE,PHOTO_SIZE),method=Image.Resampling.LANCZOS)
            clean=Image.new("RGBA",image.size)
            clean.paste(image)
            output=BytesIO()
            clean.save(output,format="PNG")
            return output.getvalue()
    except (UnidentifiedImageError,OSError,Image.DecompressionBombError,ValueError) as exc:
        raise ValueError("Invalid or unsupported image") from exc

def _etag_header(request,name,*,weak=False):
    values=request.headers.getlist(name)
    if not values:return None
    if len(values)!=1 or len(values[0])>4096:raise HTTPException(400,"Invalid conditional request")
    value=values[0].strip()
    if value=="*":return value
    tags=tuple(v.strip() for v in value.split(","))
    pattern=r'(?:W/)?"[0-9a-f]{64}"' if weak else r'"[0-9a-f]{64}"'
    if not 1<=len(tags)<=32 or any(not re.fullmatch(pattern,tag) for tag in tags):
        raise HTTPException(400,"Invalid photo entity tag")
    return tags

def _matches(tags,row):
    if row is None or tags is None:return False
    expected='"'+row.checksum+'"'
    return tags=="*" or any(tag.removeprefix("W/")==expected for tag in tags)

def _check_preconditions(row,match,none):
    if match is not None and not _matches(match,row):
        raise HTTPException(412,"Profile photo has changed")
    if none is not None and _matches(none,row):
        raise HTTPException(412,"Profile photo already exists or matches")

def _photo_headers(row):
    return {"X-Content-Type-Options":"nosniff","ETag":'"'+row.checksum+'"',"Vary":"Authorization, Cookie"}

def profile_photo_router(auth):
    from PIL import Image
    from starlette.concurrency import run_in_threadpool
    router=APIRouter(prefix="/account/photo",tags=["profile"],route_class=AccountRoute)
    db=auth.db
    @router.get("/status")
    def status(response:Response,user=Depends(auth.current_user)):
        with db.transaction() as session:
            row=session.get(ProfilePhoto,user["id"])
            if row is not None:response.headers["ETag"]='"'+row.checksum+'"'
            return {"present":row is not None,"updated_at":row.updated_at if row else None,"max_bytes":MAX_UPLOAD,"size":PHOTO_SIZE}
    @router.get("")
    @router.head("")
    def read(request:Request,user=Depends(auth.current_user)):
        match=_etag_header(request,"if-match")
        none=_etag_header(request,"if-none-match",weak=True)
        with db.transaction() as session:
            row=session.get(ProfilePhoto,user["id"])
            if row is None:raise HTTPException(404,"No profile photo")
            _check_preconditions(row,match,None)
            headers=_photo_headers(row)
            if _matches(none,row):return Response(status_code=304,headers=headers)
            if request.method=="HEAD":
                return Response(media_type="image/png",headers={**headers,"Content-Length":str(len(row.image))})
            return Response(row.image,media_type="image/png",headers=headers)
    @router.put("")
    async def replace(request:Request,response:Response,user=Depends(auth.current_user)):
        media=request.headers.getlist("content-type")
        media_type=media[0].split(";",1)[0].strip().lower() if len(media)==1 else ""
        if media_type not in ("image/png","image/jpeg","image/webp"):
            raise HTTPException(415,"Unsupported image type")
        lengths=request.headers.getlist("content-length")
        if lengths:
            if len(lengths)!=1 or not re.fullmatch(r"[0-9]{1,12}",lengths[0]):
                raise HTTPException(400,"Invalid content length")
            if int(lengths[0])>MAX_UPLOAD:raise HTTPException(413,"Image exceeds upload limit")
        match=_etag_header(request,"if-match")
        none=_etag_header(request,"if-none-match",weak=True)
        data=bytearray()
        async for chunk in request.stream():
            if len(data)+len(chunk)>MAX_UPLOAD:raise HTTPException(413,"Image exceeds upload limit")
            data.extend(chunk)
        try:image=await run_in_threadpool(normalize_photo,bytes(data),media_type=media_type)
        except ValueError:raise HTTPException(422,"Invalid or unsupported image") from None
        checksum=hashlib.sha256(image).hexdigest()
        def persist():
            with db.transaction() as session:
                # Lock the owner row to serialize first-time upload and replacement.
                if session.execute(update(User).where(User.id==user["id"]).values(email=User.email)).rowcount!=1:
                    raise HTTPException(401,"Unknown user")
                row=session.get(ProfilePhoto,user["id"])
                _check_preconditions(row,match,none)
                if row is not None and row.checksum==checksum:
                    return {"present":True,"updated_at":row.updated_at,"size":PHOTO_SIZE}
                if row is None:
                    row=ProfilePhoto(user_id=user["id"])
                    session.add(row)
                row.image=image;row.checksum=checksum;row.updated_at=int(time.time())
                return {"present":True,"updated_at":row.updated_at,"size":PHOTO_SIZE}
        result=await run_in_threadpool(persist)
        response.headers["ETag"]='"'+checksum+'"'
        return result
    @router.delete("",status_code=204)
    def remove(request:Request,user=Depends(auth.current_user)):
        match=_etag_header(request,"if-match")
        none=_etag_header(request,"if-none-match",weak=True)
        with db.transaction() as session:
            session.execute(update(User).where(User.id==user["id"]).values(email=User.email))
            row=session.get(ProfilePhoto,user["id"])
            _check_preconditions(row,match,none)
            session.execute(delete(ProfilePhoto).where(ProfilePhoto.user_id==user["id"]))
        return Response(status_code=204)
    return router

def install_profile_photos(app,auth,*,prefix="/api"):
    if getattr(app.state,"mss_profile_photos_installed",False):return False
    app.include_router(profile_photo_router(auth),prefix=prefix)
    app.state.mss_profile_photos_installed=True
    return True


def install_profile_photos_from_env(app,auth):
    import os
    value=os.getenv("PYWEB_PROFILE_PHOTOS","false").lower()
    if value not in ("true","false"):raise ValueError("PYWEB_PROFILE_PHOTOS must be true or false")
    return install_profile_photos(app,auth) if value=="true" else False
