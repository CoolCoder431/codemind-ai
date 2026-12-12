from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Repository(Base):
    __tablename__ = "repositories"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    github_url: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        unique=True
    )

    language: Mapped[str] = mapped_column(
        String(100),
        default="Unknown"
    )