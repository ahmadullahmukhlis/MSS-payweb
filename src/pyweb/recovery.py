"""One-time MFA recovery codes; raw values are returned only at enrollment."""
import secrets
from sqlalchemy import String, Integer, ForeignKey, delete, select
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model
from .security import digest, BrowserSession

class RecoveryCode(Model):
    __tablename__ = 'mfa_recovery_codes'
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)

class RecoveryCodes:
    @staticmethod
    def replace(s, user_id, count=10):
        if type(user_id) is not int or not 1<=user_id<2**63:
            raise ValueError("Invalid recovery identity")
        if type(count) is not int or not 1 <= count <= 20:
            raise ValueError('Invalid recovery code count')
        codes = []
        for _ in range(count*4):
            candidate=secrets.token_hex(16)
            if candidate not in codes:codes.append(candidate)
            if len(codes)==count:break
        if len(codes)!=count:raise RuntimeError("Recovery code generation failed")
        result=s.execute(delete(RecoveryCode).where(RecoveryCode.user_id == user_id))
        result.close()
        s.add_all([RecoveryCode(user_id=user_id, digest=digest(code)) for code in codes])
        return codes

    @staticmethod
    def consume(s, user_id, code):
        if type(user_id) is not int or not 1<=user_id<2**63:
            return False
        if not isinstance(code, str) or len(code) != 32 or any(c not in '0123456789abcdef' for c in code):
            return False
        result=s.execute(delete(RecoveryCode).where(RecoveryCode.user_id == user_id, RecoveryCode.digest == digest(code)))
        try:return result.rowcount==1
        finally:result.close()

    @staticmethod
    def revoke_all(s,user_id,*,confirmed=False):
        """Invalidate outstanding recovery codes in the caller's transaction."""
        if type(user_id) is not int or not 1<=user_id<2**63:
            raise ValueError("Invalid recovery identity")
        if confirmed is not True:
            raise PermissionError("Recovery revocation requires confirmation")
        result=s.execute(delete(RecoveryCode).where(RecoveryCode.user_id==user_id))
        try:return result.rowcount
        finally:result.close()

    @staticmethod
    def revoke_selected(s,user_id,codes,*,confirmed=False):
        if type(user_id) is not int or not 1<=user_id<2**63:
            raise ValueError("Invalid recovery identity")
        if confirmed is not True:
            raise PermissionError("Recovery revocation requires confirmation")
        if not isinstance(codes,(list,tuple)) or not 1<=len(codes)<=20:
            raise ValueError("Invalid recovery selection")
        if any(not isinstance(code,str) or len(code)!=32 or any(c not in "0123456789abcdef" for c in code) for code in codes):
            raise ValueError("Invalid recovery code")
        if len(set(codes))!=len(codes):
            raise ValueError("Duplicate recovery code")
        result=s.execute(delete(RecoveryCode).where(RecoveryCode.user_id==user_id,RecoveryCode.digest.in_([digest(code) for code in codes])))
        try:return result.rowcount
        finally:result.close()

    @staticmethod
    def counts(s,user_ids):
        from sqlalchemy import func
        if not isinstance(user_ids,(list,tuple)) or not 1<=len(user_ids)<=100:
            raise ValueError("Invalid recovery identity selection")
        if any(type(uid) is not int or not 1<=uid<2**63 for uid in user_ids):
            raise ValueError("Invalid recovery identity")
        if len(set(user_ids))!=len(user_ids):
            raise ValueError("Duplicate recovery identity")
        result=dict.fromkeys(user_ids,0)
        rows=s.execute(select(RecoveryCode.user_id,func.count()).where(RecoveryCode.user_id.in_(user_ids)).group_by(RecoveryCode.user_id))
        try:
            for uid,count in rows:result[uid]=count
        finally:rows.close()
        return result

    @staticmethod
    def health(s,user_id,*,minimum=3):
        if type(minimum) is not int or not 1<=minimum<=20:
            raise ValueError("Invalid recovery threshold")
        remaining=RecoveryCodes.count(s,user_id)
        return {"remaining":remaining,"depleted":remaining==0,"rotation_recommended":remaining<minimum}

    @staticmethod
    def count(s, user_id):
        if type(user_id) is not int or not 1<=user_id<2**63:
            raise ValueError("Invalid recovery identity")
        from sqlalchemy import func
        return s.scalar(select(func.count()).select_from(RecoveryCode).where(RecoveryCode.user_id == user_id))
