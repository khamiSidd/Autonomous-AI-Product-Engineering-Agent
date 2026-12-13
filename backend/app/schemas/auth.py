from typing import Literal

from pydantic import BaseModel, Field


RoleName = Literal["admin", "requester", "engineer", "product_manager", "stakeholder"]


class BootstrapRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=12, max_length=256)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=256)


class UserCreateRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=12, max_length=256)
    role: RoleName


class UserUpdateRequest(BaseModel):
    role: RoleName | None = None
    is_active: bool | None = None
