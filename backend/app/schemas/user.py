from pydantic import BaseModel

from app.models.enums import RoleEnum


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: RoleEnum
    village_id: int | None

    class Config:
        from_attributes = True
