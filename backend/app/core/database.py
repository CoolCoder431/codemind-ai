
from pathlib import Path

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


class Base(DeclarativeBase):
    pass


BASE_DIR = Path(__file__).resolve().parents[2]

server_public_key = (
    BASE_DIR / "certs" / "mysql-public-key.pem"
).read_bytes()


engine = create_async_engine(
    settings.DATABASE_URL,
    echo=True,
    connect_args={
        "server_public_key": server_public_key
    }
)


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
