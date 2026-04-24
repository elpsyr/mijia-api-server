from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"


class LoginResponse(BaseModel):
    logged_in: bool = Field(description="Whether the Xiaomi account is already authenticated.")
    qr_url: str | None = Field(default=None, description="QR code image URL when login is pending.")
    detail: str = Field(description="Extra state description for the client.")


class DeviceListResponse(BaseModel):
    devices: list[dict[str, Any]]


class DevicePropertyResponse(BaseModel):
    did: str
    property: str
    value: Any


class DevicePropertySetRequest(BaseModel):
    value: Any = Field(description="Property value to set. Supports bool, int, float, and string.")


class DevicePropertySetResponse(BaseModel):
    did: str
    property: str
    value: Any
    success: bool = True
