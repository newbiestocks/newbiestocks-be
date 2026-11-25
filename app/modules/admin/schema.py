"""Validasi permintaan penugasan role."""
from pydantic import BaseModel, Field, field_validator

class UserRolesInput(BaseModel):
    roles: list[str] = Field(min_length=1, max_length=20)
    @field_validator('roles')
    @classmethod
    def normalize_roles(cls, values):
        roles = [item.strip().lower() for item in values]
        if any(not role or len(role) > 40 for role in roles) or len(set(roles)) != len(roles):
            raise ValueError('Role tidak valid atau duplikat')
        return sorted(roles)

class RolePermissionsInput(BaseModel):
    permissions: list[str] = Field(max_length=200)
    @field_validator('permissions')
    @classmethod
    def normalize_permissions(cls, values):
        codes = [item.strip().lower() for item in values]
        if any(not code or len(code) > 80 for code in codes) or len(set(codes)) != len(codes):
            raise ValueError('Permission tidak valid atau duplikat')
        return sorted(codes)

class UserStatusInput(BaseModel):
    is_active: bool = Field(strict=True)
