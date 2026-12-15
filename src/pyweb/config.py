import os
from dataclasses import dataclass
from dotenv import load_dotenv

@dataclass(frozen=True)
class Settings:
    name: str = 'PyWeb'
    environment: str = 'local'
    debug: bool = False
    database_url: str = 'sqlite:///database/app.sqlite3'
    cors_origins: tuple[str,...] = ()
    @classmethod
    def load(cls, *, env_file=".env"):
        """Load an explicitly selected dotenv file without overriding process variables."""
        if env_file is not None:
            load_dotenv(dotenv_path=env_file,override=False)
        return cls(os.getenv('APP_NAME','PyWeb'), os.getenv('APP_ENV','local'),
                   os.getenv('APP_DEBUG','false').lower() == 'true',
                   os.getenv('DATABASE_URL','sqlite:///database/app.sqlite3'),
                   tuple(s.strip() for s in os.getenv('CORS_ORIGINS','').split(',') if s.strip()))
