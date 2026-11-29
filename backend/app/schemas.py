import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=4, max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Name must not be blank.")
        return normalized

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(normalized):
            raise ValueError("A valid email address is required.")
        return normalized


class LoginRequest(BaseModel):
    email: str = Field(min_length=4, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(normalized):
            raise ValueError("A valid email address is required.")
        return normalized


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=32, max_length=200)


class LogoutRequest(BaseModel):
    refresh_token: str | None = Field(default=None, min_length=32, max_length=200)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    token_type: str = "bearer"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str
    is_active: bool
    created_at: datetime


class CaseCreateRequest(BaseModel):
    case_name: str = Field(min_length=1, max_length=150)
    imaging_modality: str | None = Field(default=None, max_length=50)
    target_vessel: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    notes: str | None = Field(default=None, max_length=2000)
    status: str | None = Field(default="pending", max_length=30)

    @field_validator("case_name")
    @classmethod
    def normalize_case_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Case name must not be blank.")
        return normalized


class CaseUpdateRequest(BaseModel):
    case_name: str | None = Field(default=None, min_length=1, max_length=150)
    imaging_modality: str | None = Field(default=None, max_length=50)
    target_vessel: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    notes: str | None = Field(default=None, max_length=2000)
    status: str | None = Field(default=None, max_length=30)


class CaseResponse(BaseModel):
    case_id: int
    user_id: str
    case_name: str
    imaging_modality: str | None
    target_vessel: str | None
    status: str
    description: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    latest_analysis: dict | None = None


class ImageResponse(BaseModel):
    image_id: int
    case_id: int
    original_filename: str
    stored_filename: str
    storage_path: str
    file_format: str
    width: int
    height: int
    file_size: int
    uploaded_at: datetime
    image_url: str


class AnalysisSummaryResponse(BaseModel):
    analysis_id: int
    image_id: int
    model_name: str
    analysis_status: str
    created_at: datetime
    completed_at: datetime | None
    error_message: str | None
    result_summary: dict | None


class CaseDeleteResponse(BaseModel):
    message: str
    case_id: int