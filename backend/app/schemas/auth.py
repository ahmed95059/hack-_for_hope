from pydantic import BaseModel, field_validator


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email:
            raise ValueError("email invalide: format attendu local@domaine")
        local, domain = email.split("@", 1)
        if not local or not domain or "." not in domain and domain != "localhost":
            raise ValueError("email invalide: domaine manquant")
        return email


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str
