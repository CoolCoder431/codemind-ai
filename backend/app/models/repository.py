
from datetime import datetime

from sqlalchemy import (
    String,
    Integer,
    Text,
    DateTime
)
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

    ingestion_status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    ingestion_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    scanned_files: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    parsed_files: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    total_chunks: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    indexed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
