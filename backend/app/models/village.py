from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Village(Base, TimestampMixin):
    __tablename__ = "villages"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    zone: Mapped[str] = mapped_column(String(128), nullable=False)

    users = relationship("User", back_populates="village")
    reports = relationship("Report", back_populates="village")
