from datetime import datetime
from pydantic import BaseModel, Field

from app.models.enums import FormTypeEnum, ReportStatusEnum, TriageCategoryEnum, UrgencyEnum


class ReportCreate(BaseModel):
    is_anonymous: bool = False
    program_name: str = Field(min_length=2, max_length=128)
    abuser_first_name: str = Field(min_length=2, max_length=128)
    abuser_last_name: str = Field(min_length=2, max_length=128)
    child_first_name: str = Field(min_length=2, max_length=128)
    child_last_name: str = Field(min_length=2, max_length=128)
    incident_type: str = Field(min_length=3, max_length=128)
    urgency: UrgencyEnum
    description: str = Field(min_length=5, max_length=10000)
    child_pseudo_code: str | None = Field(default=None, min_length=3, max_length=64)


class ReportOut(BaseModel):
    id: int
    created_by: int | None
    village_id: int
    is_anonymous: bool
    program_name: str
    incident_type: str
    urgency: UrgencyEnum
    status: ReportStatusEnum
    public_status: str
    triage_category: TriageCategoryEnum | None
    severity_score: int
    child_pseudo_code: str
    created_at: datetime

    class Config:
        from_attributes = True


class ReportDetailOut(ReportOut):
    description: str
    abuser_first_name: str
    abuser_last_name: str
    child_first_name: str
    child_last_name: str


class TriageRequest(BaseModel):
    triage_category: TriageCategoryEnum
    note: str | None = None


class AssignRequest(BaseModel):
    assignee_user_id: int


class UpdateStatusRequest(BaseModel):
    status: ReportStatusEnum
    note: str | None = None


class FormCreateRequest(BaseModel):
    form_type: FormTypeEnum
    payload: dict


class ActionPlanCreateRequest(BaseModel):
    payload: dict


class FinalReportCreateRequest(BaseModel):
    payload: dict


class AnonymizeRequest(BaseModel):
    notes: str | None = None


class AIGenerateRequest(BaseModel):
    model_name: str = "rules+template-v1"
