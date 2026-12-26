"""Private profile photos, normalized to a small PNG and stored transactionally."""
from io import BytesIO
import hashlib
import time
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

def normalize_photo(data):
    from PIL import Image, ImageOps, UnidentifiedImageError
    if not isinstance(data,bytes) or not 0<len(data)<=MAX_UPLOAD:
        raise ValueError("Invalid image size")
    try:
        with Image.open(BytesIO(data)) as original:
            if original.format not in ("PNG","JPEG","WEBP") or original.width*original.height>MAX_PIXELS or getattr(original,"is_animated",False):
                raise ValueError("Unsupported image")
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

def profile_photo_router(auth):
    from PIL import Image
    from starlette.concurrency import run_in_threadpool
    router=APIRouter(prefix="/account/photo",tags=["profile"],route_class=AccountRoute)
    db=auth.db
    @router.get("/status")
    def status(user=Depends(auth.current_user)):
        with db.transaction() as session:
            row=session.get(ProfilePhoto,user["id"])
            return {"present":row is not None,"updated_at":row.updated_at if row else None,"max_bytes":MAX_UPLOAD,"size":PHOTO_SIZE}
    @router.get("")
    def read(user=Depends(auth.current_user)):
        with db.transaction() as session:
            row=session.get(ProfilePhoto,user["id"])
            if row is None:raise HTTPException(404,"No profile photo")
            return Response(row.image,media_type="image/png",headers={"X-Content-Type-Options":"nosniff","ETag":'"'+row.checksum+'"'})
    @router.put("")
    async def replace(request:Request,user=Depends(auth.current_user)):
        if request.headers.get("content-type","").split(";",1)[0].lower() not in ("image/png","image/jpeg","image/webp"):
            raise HTTPException(415,"Unsupported image type")
        data=bytearray()
        async for chunk in request.stream():
            if len(data)+len(chunk)>MAX_UPLOAD:raise HTTPException(413,"Image exceeds upload limit")
            data.extend(chunk)
        try:image=await run_in_threadpool(normalize_photo,bytes(data))
        except ValueError:raise HTTPException(422,"Invalid or unsupported image") from None
        checksum=hashlib.sha256(image).hexdigest()
        def persist():
            with db.transaction() as session:
                # Lock the owner row to serialize first-time upload and replacement.
                if session.execute(update(User).where(User.id==user["id"]).values(email=User.email)).rowcount!=1:
                    raise HTTPException(401,"Unknown user")
                row=session.get(ProfilePhoto,user["id"])
                if row is None:
                    row=ProfilePhoto(user_id=user["id"])
                    session.add(row)
                row.image=image;row.checksum=checksum;row.updated_at=int(time.time())
                return {"present":True,"updated_at":row.updated_at,"size":PHOTO_SIZE}
        return await run_in_threadpool(persist)
    @router.delete("",status_code=204)
    def remove(user=Depends(auth.current_user)):
        with db.transaction() as session:
            session.execute(update(User).where(User.id==user["id"]).values(email=User.email))
            session.execute(delete(ProfilePhoto).where(ProfilePhoto.user_id==user["id"]))
        return Response(status_code=204)
    return router

def install_profile_photos(app,auth,*,prefix="/api"):
    if getattr(app.state,"mss_profile_photos_installed",False):return False
    app.include_router(profile_photo_router(auth),prefix=prefix)
    app.state.mss_profile_photos_installed=True
    return True
