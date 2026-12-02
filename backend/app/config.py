# ayarlar .env den geliyor
import os

from dotenv import load_dotenv

load_dotenv()


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} ortam değişkeni tanımlı değil. .env dosyanızı kontrol edin.")
    return value


DATABASE_URL: str = _required("DATABASE_URL")
SECRET_KEY: str = _required("SECRET_KEY")
ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

# frontend adresleri, virgülle ayır
CORS_ORIGINS: list[str] = [
    o.strip()
    for o in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5500,http://localhost:5500",
    ).split(",")
    if o.strip()
]
