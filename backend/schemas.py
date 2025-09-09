from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field



class RoomBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    capacity: int = Field(..., ge=1)
    location: Optional[str] = Field(default=None, max_length=200)
    has_projector: bool = False
    equipment: Optional[str] = Field(default=None, description='np. "tv,wifi,whiteboard"')


class RoomCreate(RoomBase):
    pass


class RoomUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    capacity: Optional[int] = Field(default=None, ge=1)
    location: Optional[str] = Field(default=None, max_length=200)
    has_projector: Optional[bool] = None
    equipment: Optional[str] = None


class RoomOut(RoomBase):
    id: int

    class Config:
        from_attributes = True



DEFAULT_TZ = "Europe/Warsaw"


class ReservationCreate(BaseModel):
    room_id: int
    title: str = Field(..., min_length=2, max_length=200)
    start: datetime 
    end: datetime
    timezone: str = DEFAULT_TZ
    user_name: Optional[str] = Field(default=None, max_length=120)
    user_email: Optional[str] = Field(default=None, max_length=120)


class ReservationOut(BaseModel):
    id: int
    room_id: int
    title: str
    start_utc: datetime
    end_utc: datetime
    user_name: Optional[str]
    user_email: Optional[str]

    class Config:
        from_attributes = True