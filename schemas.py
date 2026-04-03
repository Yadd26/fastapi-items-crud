from pydantic import BaseModel, ConfigDict
from typing import Optional


# ---------------------------------------------------------------------------
# Item schemas
# ---------------------------------------------------------------------------
class ItemCreate(BaseModel):
    """Schema untuk membuat / mengupdate item."""

    name: str
    description: Optional[str] = None
    price: float


class ItemResponse(BaseModel):
    """Schema Pydantic untuk validasi output item."""

    id: int
    name: str
    description: Optional[str] = None
    price: float

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# User schemas
# ---------------------------------------------------------------------------
class UserCreate(BaseModel):
    """Schema untuk registrasi user baru."""

    username: str
    password: str


class UserResponse(BaseModel):
    """Schema output user (tanpa password)."""

    id: int
    username: str
    role: str

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Token schema
# ---------------------------------------------------------------------------
class Token(BaseModel):
    """Schema output token JWT."""

    access_token: str
    token_type: str
