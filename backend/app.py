import os
from pathlib import Path
from typing import List, Optional
from datetime import datetime, date

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import select, and_
from sqlalchemy.orm import Session

from .db import engine, get_db
from .models import Base, Room, Reservation
from .schemas import (
    RoomCreate, RoomUpdate, RoomOut,
    ReservationCreate, ReservationOut, DEFAULT_TZ
)
from .time_utils import to_utc, day_bounds_utc

Base.metadata.create_all(bind=engine)

app = FastAPI(title="GLP - System rezerwacji sal (Rooms + Reservations)", version="0.2.1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "null",
    ],
    allow_origin_regex=".*",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

class HealthOut(BaseModel):
    status: str
    db_url: str

@app.get("/health", response_model=HealthOut)
def health():
    from .db import DB_URL
    return HealthOut(status="ok", db_url=DB_URL)

@app.post("/rooms", response_model=RoomOut, status_code=201)
def create_room(payload: RoomCreate, db: Session = Depends(get_db)):
    exists = db.scalar(select(Room).where(Room.name == payload.name))
    if exists:
        raise HTTPException(status_code=409, detail="Room with this name already exists")
    room = Room(
        name=payload.name.strip(),
        capacity=payload.capacity,
        location=(payload.location or None),
        has_projector=bool(payload.has_projector),
        equipment=(payload.equipment or None),
    )
    db.add(room)
    db.commit()
    db.refresh(room)
    return room

@app.get("/rooms", response_model=List[RoomOut])
def list_rooms(db: Session = Depends(get_db)):
    rooms = db.scalars(select(Room).order_by(Room.name.asc())).all()
    return rooms

@app.get("/rooms/{room_id}", response_model=RoomOut)
def get_room(room_id: int, db: Session = Depends(get_db)):
    room = db.get(Room, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return room

@app.put("/rooms/{room_id}", response_model=RoomOut)
def update_room(room_id: int, payload: RoomUpdate, db: Session = Depends(get_db)):
    room = db.get(Room, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    if payload.name is not None:
        if payload.name != room.name:
            conflict = db.scalar(select(Room).where(Room.name == payload.name))
            if conflict:
                raise HTTPException(status_code=409, detail="Another room with this name already exists")
        room.name = payload.name.strip()

    if payload.capacity is not None:
        room.capacity = payload.capacity
    if payload.location is not None:
        room.location = payload.location or None
    if payload.has_projector is not None:
        room.has_projector = bool(payload.has_projector)
    if payload.equipment is not None:
        room.equipment = payload.equipment or None

    db.commit()
    db.refresh(room)
    return room

@app.delete("/rooms/{room_id}", status_code=204)
def delete_room(room_id: int, db: Session = Depends(get_db)):
    room = db.get(Room, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    db.delete(room)
    db.commit()
    return None



def _ensure_room(db: Session, room_id: int) -> Room:
    room = db.get(Room, room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return room

def _check_overlap(db: Session, room_id: int, start_utc: datetime, end_utc: datetime, exclude_reservation_id: Optional[int] = None):
    """
    Пересечение существует, если:
      existing.start_utc < new.end_utc AND existing.end_utc > new.start_utc
    """
    q = select(Reservation).where(
        Reservation.room_id == room_id,
        Reservation.start_utc < end_utc,
        Reservation.end_utc > start_utc,
    )
    if exclude_reservation_id is not None:
        q = q.where(Reservation.id != exclude_reservation_id)
    return db.scalar(q)

@app.post("/reservations", response_model=ReservationOut, status_code=201)
def create_reservation(payload: ReservationCreate, db: Session = Depends(get_db)):
    _ensure_room(db, payload.room_id)
    if payload.end <= payload.start:
        raise HTTPException(status_code=400, detail="End must be after start")
    try:
        start_utc = to_utc(payload.start, payload.timezone or DEFAULT_TZ)
        end_utc = to_utc(payload.end, payload.timezone or DEFAULT_TZ)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    conflict = _check_overlap(db, payload.room_id, start_utc, end_utc)
    if conflict:
        raise HTTPException(status_code=409, detail="Time slot overlaps with another reservation")

    r = Reservation(
        room_id=payload.room_id,
        title=payload.title.strip(),
        start_utc=start_utc,
        end_utc=end_utc,
        user_name=payload.user_name or None,
        user_email=payload.user_email or None,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return r

@app.get("/reservations", response_model=List[ReservationOut])
def list_reservations(
    db: Session = Depends(get_db),
    room_id: Optional[int] = Query(default=None),
    day: Optional[date] = Query(default=None),
    timezone: str = Query(default=DEFAULT_TZ),
):
    q = select(Reservation)
    if room_id is not None:
        q = q.where(Reservation.room_id == room_id)

    if day is not None:
        try:
            day_start_utc, day_end_utc = day_bounds_utc(day, timezone)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        q = q.where(
            and_(
                Reservation.start_utc <= day_end_utc,
                Reservation.end_utc >= day_start_utc,
            )
        )

    q = q.order_by(Reservation.start_utc.asc())
    items = db.scalars(q).all()
    return items

@app.delete("/reservations/{res_id}", status_code=204)
def delete_reservation(res_id: int, db: Session = Depends(get_db)):
    r = db.get(Reservation, res_id)
    if not r:
        raise HTTPException(status_code=404, detail="Reservation not found")
    db.delete(r)
    db.commit()
    return None



class AvailabilityOut(BaseModel):
    room_id: int
    room_name: str
    capacity: int
    location: Optional[str]
    has_projector: bool
    equipment: Optional[str]

@app.get("/availability", response_model=List[AvailabilityOut])
def check_availability(
    start: datetime = Query(..., description="Start (ISO); naive = local time"),
    end: datetime = Query(..., description="End (ISO); naive = local time"),
    timezone: str = Query(DEFAULT_TZ),
    min_capacity: Optional[int] = Query(default=None, ge=1),
    has_projector: Optional[bool] = Query(default=None),
    equipment: Optional[str] = Query(default=None, description="comma-separated, e.g. wifi,tv"),
    db: Session = Depends(get_db),
):
    if end <= start:
        raise HTTPException(status_code=400, detail="End must be after start")
    try:
        start_utc = to_utc(start, timezone)
        end_utc = to_utc(end, timezone)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    q = select(Room)
    if min_capacity is not None:
        q = q.where(Room.capacity >= min_capacity)
    if has_projector is not None:
        q = q.where(Room.has_projector == has_projector)
    rooms = db.scalars(q).all()

    requested_equip = None
    if equipment:
        requested_equip = {e.strip().lower() for e in equipment.split(",") if e.strip()}

    def room_matches_equipment(room: Room) -> bool:
        if not requested_equip:
            return True
        if not room.equipment:
            return False
        have = {e.strip().lower() for e in (room.equipment or "").split(",") if e.strip()}
        return requested_equip.issubset(have)

    rooms = [r for r in rooms if room_matches_equipment(r)]

    available: List[AvailabilityOut] = []
    for r in rooms:
        conflict = _check_overlap(db, r.id, start_utc, end_utc)
        if not conflict:
            available.append(AvailabilityOut(
                room_id=r.id,
                room_name=r.name,
                capacity=r.capacity,
                location=r.location,
                has_projector=r.has_projector,
                equipment=r.equipment
            ))
    return available
