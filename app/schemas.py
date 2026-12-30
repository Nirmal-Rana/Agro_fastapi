from datetime import datetime
from typing import List
from typing import Optional
from pydantic import BaseModel, EmailStr, Field

class SignupIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=30)
    farm_location: Optional[str] = Field(default=None, max_length=160)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    name: str


class AIDiagnosis(BaseModel):
    crop: str
    healthy: bool
    disease: str
    confidence: str
    severity: str
    symptoms: str
    solutions: List[str]
    preventions: List[str]


class ScanOut(BaseModel):
    id: int
    crop: str
    disease: str
    confidence: str
    severity: str
    symptoms: str
    solutions: List[str]
    preventions: List[str]
    image_url: str
    created_at: datetime
