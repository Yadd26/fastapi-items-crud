from pydantic import BaseModel, ConfigDict
from typing import Optional


class ItemResponse(BaseModel):
    """Schema Pydantic untuk validasi output item."""

    id: int
    name: str
    description: Optional[str] = None
    price: float

    model_config = ConfigDict(from_attributes=True)
