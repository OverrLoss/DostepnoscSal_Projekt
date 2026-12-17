"""Pydantic schemas dla API serwera."""
from __future__ import annotations

from pydantic import BaseModel, Field


class DeviceClaimRequest(BaseModel):
    client_id: str = Field(..., min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    name: str | None = Field(None, max_length=80)
    device_type: str | None = "kiosk"

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)

class RoleLoginRequest(BaseModel):
    mode: str = Field(..., pattern="^(guide|operator)$")
    password: str = Field(..., min_length=1, max_length=128)
    room_id: str | None = Field(None, max_length=64)
    user_id: str | None = Field(None, max_length=64)

class StatusChangeRequest(BaseModel):
    status: str = Field(..., pattern="^(free|occupied)$")
    is_break: bool = False
    occupant_name: str | None = Field(None, max_length=40)

class OccupantChangeRequest(BaseModel):
    occupant_name: str | None = Field(None, max_length=40)

class GuideAssignRequest(BaseModel):
    group_size: int = Field(1, ge=1, le=100)

class GuideEventCreateRequest(BaseModel):
    room_id: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=120)
    starts_at: str = Field(..., min_length=1, max_length=64)
    duration_minutes: int = Field(15, ge=1, le=480)

class AlertLimitChangeRequest(BaseModel):
    alert_limit_seconds: int | None = Field(None, ge=1)
    limit_seconds: int | None = None

class SystemSettingsUpdateRequest(BaseModel):
    default_alert_limit_seconds: int | None = Field(None, ge=1)
    max_alert_limit_seconds: int | None = Field(None, ge=1)
    guide_assignments_enabled: bool | None = None
    login_mode: str | None = Field(None, pattern="^(classic|tabbed)$")
    guide_password: str | None = Field(None, max_length=128)
    operator_password: str | None = Field(None, max_length=128)

class ForceRefreshRequest(BaseModel):
    message: str | None = Field(None, max_length=120)

class CreateRoomRequest(BaseModel):
    id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=80)
    location: str | None = Field("", max_length=80)
    floor: str = Field("Parter", min_length=1, max_length=40)
    category: str = Field("Laboratorium", min_length=1, max_length=40)
    description: str | None = Field("", max_length=500)
    capacity: int = Field(30, ge=0, le=1000)
    posX: float | None = Field(None, ge=-50000, le=50000)
    posY: float | None = Field(None, ge=-50000, le=50000)
    svg_id: str | None = Field(None, max_length=64)
    customNote: str | None = Field("", max_length=500)
    default_alert_limit_seconds: int | None = Field(None, ge=1)

class UpdateRoomRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=80)
    location: str | None = Field(None, max_length=80)
    floor: str | None = Field(None, min_length=1, max_length=40)
    category: str | None = Field(None, min_length=1, max_length=40)
    description: str | None = Field(None, max_length=500)
    capacity: int | None = Field(None, ge=0, le=1000)
    posX: float | None = Field(None, ge=-50000, le=50000)
    posY: float | None = Field(None, ge=-50000, le=50000)
    operator_id: str | None = Field(None, max_length=64)
    svg_id: str | None = Field(None, max_length=64)
    customNote: str | None = Field(None, max_length=500)
    default_alert_limit_seconds: int | None = Field(None, ge=1)

class RoomLocksRequest(BaseModel):
    lock_status: bool | None = None
    lock_info: bool | None = None
    lock_layout: bool | None = None

class RoomPositionRequest(BaseModel):
    posX: float = Field(..., ge=-50000, le=50000)
    posY: float = Field(..., ge=-50000, le=50000)

class RoomLayoutRequest(BaseModel):
    scale: float = Field(1.0, ge=0.4, le=3.0)
    angle: float = Field(0.0, ge=-360, le=360)

class RoomPathRequest(BaseModel):
    path: str = Field(..., max_length=2000)

class ResetPositionsRequest(BaseModel):
    floor: str | None = Field(None, max_length=40)

class ReorderRoomsRequest(BaseModel):
    roomIds: list[str] = Field(..., max_length=500)

class CreateUserRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(..., min_length=8, max_length=128)
    display_name: str = Field(..., min_length=1, max_length=80)
    role: str = Field(..., pattern="^(admin|operator|guide)$")
    room_id: str | None = Field(None, max_length=64)

class UpdateUserRequest(BaseModel):
    display_name: str | None = Field(None, max_length=80)
    role: str | None = Field(None, pattern="^(admin|operator|guide)$")
    room_id: str | None = Field(None, max_length=64)
    is_active: bool | None = None
    password: str | None = Field(None, min_length=8, max_length=128)

class PasswordResetRequest(BaseModel):
    new_password: str | None = Field(None, max_length=128)

class RegisterDeviceRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    room_id: str | None = Field(None, max_length=64)
    device_type: str | None = Field(None, max_length=20)

class DeviceResolveRequest(BaseModel):
    code: str = Field(..., min_length=4, max_length=32)

class DeviceDisplayRequest(BaseModel):
    mode: str = Field(..., pattern="^(code|message|normal)$")
    message: str | None = Field(None, max_length=200)
    duration_seconds: int = Field(60, ge=5, le=3600)

class UpdateDeviceRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=80)
    room_id: str | None = Field(None, max_length=64)
    is_active: bool | None = None
    device_type: str | None = Field(None, max_length=20)

class DeviceAlertLimitRequest(BaseModel):
    limit_seconds: int | None = None
    alert_limit_seconds: int | None = None

