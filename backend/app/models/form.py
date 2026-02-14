from sqlalchemy import Enum, ForeignKey, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import FormTypeEnum


class ReportForm(Base, TimestampMixin):
    __tablename__ = "report_forms"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), nullable=False, index=True)
    form_type: Mapped[FormTypeEnum] = mapped_column(Enum(FormTypeEnum), nullable=False, index=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    author_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    report = relationship("Report", back_populates="forms")


class ActionPlan(Base, TimestampMixin):
    __tablename__ = "action_plans"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), nullable=False, index=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    director_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    report = relationship("Report", back_populates="action_plans")


class FinalReport(Base, TimestampMixin):
    __tablename__ = "final_reports"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), nullable=False, index=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    national_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    report = relationship("Report", back_populates="final_reports")
