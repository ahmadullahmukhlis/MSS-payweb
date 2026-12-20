from argon2 import PasswordHasher
from argon2.exceptions import VerificationError,InvalidHashError
from argon2 import extract_parameters

class Passwords:
    """Use Argon2 defaults, bounding untrusted encoded hash work factors."""
    def __init__(self,hasher=None):
        self.hasher=PasswordHasher() if hasher is None else hasher
        if not isinstance(self.hasher,PasswordHasher):raise TypeError("PasswordHasher required")
    def _password(self,password):
        if not isinstance(password,str) or not 1<=len(password.encode("utf-8"))<=1024:raise ValueError("Invalid password length")
    def _encoded(self,encoded):
        if not isinstance(encoded,str) or len(encoded)>512:return False
        try:p=extract_parameters(encoded)
        except (InvalidHashError,ValueError):return False
        return 1<=p.time_cost<=10 and 8<=p.memory_cost<=262144 and 1<=p.parallelism<=16 and 8<=p.hash_len<=128 and 8<=p.salt_len<=128
    def make(self,password):
        self._password(password)
        return self.hasher.hash(password)
    def check(self,password,encoded):
        self._password(password)
        if not self._encoded(encoded):return False
        try:return self.hasher.verify(encoded,password)
        except (VerificationError,InvalidHashError):return False
    def needs_rehash(self,encoded):
        if not self._encoded(encoded):raise ValueError("Invalid encoded password")
        return self.hasher.check_needs_rehash(encoded)
