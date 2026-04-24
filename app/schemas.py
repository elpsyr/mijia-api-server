from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: str = Field(default="ok", description="Service health status.", examples=["ok"])


class LoginResponse(BaseModel):
    logged_in: bool = Field(description="Whether the Xiaomi account is already authenticated.", examples=[True])
    qr_url: str | None = Field(
        default=None,
        description="QR code image URL when login is pending.",
        examples=["https://account.xiaomi.com/longPolling/downloadQrImg?..."],
    )
    detail: str = Field(description="Extra state description for the client.", examples=["authenticated", "scan_qr"])


class ErrorResponse(BaseModel):
    detail: str = Field(description="Error message returned by the API.", examples=["Not logged in. Call /login and scan the QR code first."])


class DeviceOwnerInfo(BaseModel):
    model_config = ConfigDict(extra="allow")

    userid: int | None = Field(default=None, description="Owner user ID in shared-device payload.", examples=[3202324039])
    nickname: str | None = Field(default=None, description="Owner nickname in shared-device payload.", examples=["3202324039"])


class DeviceInfo(BaseModel):
    model_config = ConfigDict(extra="allow")

    did: str = Field(description="Device ID.", examples=["123456789"])
    name: str | None = Field(default=None, description="Display name of the device.", examples=["Living Room Light"])
    model: str | None = Field(default=None, description="Model identifier of the device.", examples=["yeelink.light.color5"])
    home_id: int | str | None = Field(default=None, description="Home ID. Shared devices may use `shared`.", examples=[123456, "shared"])
    room_id: int | None = Field(default=None, description="Room ID.", examples=[654321])
    room_name: str | None = Field(default=None, description="Room name.", examples=["Living Room"])
    uid: int | None = Field(default=None, description="Owner user ID.", examples=[100000001])
    pid: int | None = Field(default=None, description="Product type identifier.", examples=[0])
    token: str | None = Field(default=None, description="Local token if available.", examples=["abcdef1234567890"])
    is_online: bool | None = Field(default=None, description="Whether the device is online.", examples=[True])
    owner: bool | DeviceOwnerInfo | None = Field(
        default=None,
        description="Owner flag for normal devices, or owner information object in shared-device payload.",
        examples=[False, {"userid": 3202324039, "nickname": "3202324039"}],
    )
    parent_id: str | None = Field(default=None, description="Parent device ID for sub-devices.", examples=[""])


class DeviceListResponse(BaseModel):
    devices: list[DeviceInfo] = Field(description="Combined list of owned and shared devices.")


class DevicePropertyResponse(BaseModel):
    did: str = Field(description="Device ID.", examples=["123456789"])
    property: str = Field(description="Property name.", examples=["on"])
    value: Any = Field(description="Current property value.", examples=[True, 26, "auto"])


class DevicePropertySetRequest(BaseModel):
    value: Any = Field(description="Property value to set. Supports bool, int, float, and string.")


class DevicePropertySetResponse(BaseModel):
    did: str = Field(description="Device ID.", examples=["123456789"])
    property: str = Field(description="Property name.", examples=["on"])
    value: Any = Field(description="Property value after write.", examples=[True])
    success: bool = Field(default=True, description="Whether the property write request succeeded.", examples=[True])
