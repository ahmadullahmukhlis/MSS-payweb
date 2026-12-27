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
        s.execute(delete(RecoveryCode).where(RecoveryCode.user_id == user_id))
        s.add_all([RecoveryCode(user_id=user_id, digest=digest(code)) for code in codes])
        return codes

    @staticmethod
    def consume(s, user_id, code):
        if type(user_id) is not int or not 1<=user_id<2**63:
            return False
        if not isinstance(code, str) or len(code) != 32 or any(c not in '0123456789abcdef' for c in code):
            return False
        return s.execute(delete(RecoveryCode).where(RecoveryCode.user_id == user_id, RecoveryCode.digest == digest(code))).rowcount == 1

    @staticmethod
    def count(s, user_id):
        if type(user_id) is not int or not 1<=user_id<2**63:
            raise ValueError("Invalid recovery identity")
        from sqlalchemy import func
        return s.scalar(select(func.count()).select_from(RecoveryCode).where(RecoveryCode.user_id == user_id))
