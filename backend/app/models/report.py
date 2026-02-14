from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import (
    ReportStatusEnum,
    SLAStatusEnum,
    SLAPhaseEnum,
    TriageCategoryEnum,
    UrgencyEnum,
)


class Report(Base, TimestampMixin):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    village_id: Mapped[int] = mapped_column(ForeignKey("villages.id"), nullable=False, index=True)

    incident_type: Mapped[str] = mapped_column(String(128), nullable=False)
    urgency: Mapped[UrgencyEnum] = mapped_column(Enum(UrgencyEnum), nullable=False, index=True)
    description_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    is_anonymous: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    program_name: Mapped[str] = mapped_column(String(128), nullable=False, default="Non specifie")
    abuser_first_name_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    abuser_last_name_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    child_first_name_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    child_last_name_encrypted: Mapped[str] = mapped_column(Text, nullable=False)

    status: Mapped[ReportStatusEnum] = mapped_column(
        Enum(ReportStatusEnum), nullable=False, default=ReportStatusEnum.SUBMITTED, index=True
    )
    triage_category: Mapped[TriageCategoryEnum | None] = mapped_column(Enum(TriageCategoryEnum), nullable=True)
    severity_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    child_pseudo_code: Mapped[str] = mapped_column(String(64), nullable=False)

    created_by_user = relationship("User", back_populates="created_reports", foreign_keys=[created_by])
    village = relationship("Village", back_populates="reports")

    iterations = relationship("ReportIteration", back_populates="report", order_by="ReportIteration.iteration_no")
    assignments = relationship("Assignment", back_populates="report")
    forms = relationship("ReportForm", back_populates="report")
    action_plans = relationship("ActionPlan", back_populates="report")
    final_reports = relationship("FinalReport", back_populates="report")
    attachments = relationship("Attachment", back_populates="report")
    ai_reports = relationship("AIReport", back_populates="report")

    @property
    def public_status(self) -> str:
        if self.triage_category == TriageCategoryEnum.FALSE_ALERT:
            return "FAUSSE_SIGNALEMENT"
        if self.status == ReportStatusEnum.CLOSED:
            return "CLOTURE"
        if self.status in {ReportStatusEnum.SUBMITTED, ReportStatusEnum.TRIAGED}:
            return "EN_ATTENTE"
        return "EN_COURS_DE_TRAITEMENT"


class ReportIteration(Base, TimestampMixin):
    __tablename__ = "report_iterations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), nullable=False, index=True)
    iteration_no: Mapped[int] = mapped_column(Integer, nullable=False)
    sla_phase: Mapped[SLAPhaseEnum] = mapped_column(Enum(SLAPhaseEnum), nullable=False, index=True)
    sla_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    sla_status: Mapped[SLAStatusEnum] = mapped_column(Enum(SLAStatusEnum), nullable=False, default=SLAStatusEnum.ACTIVE)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    report = relationship("Report", back_populates="iterations")


class Assignment(Base, TimestampMixin):
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), nullable=False, index=True)
    assignee_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    assigned_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    report = relationship("Report", back_populates="assignments")
