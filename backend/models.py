from sqlalchemy.orm import DeclarativeBase, relationship, Mapped, mapped_column
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, func


class Base(DeclarativeBase):
    pass


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    capacity: Mapped[int] = mapped_column(Integer)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    has_projector: Mapped[bool] = mapped_column(Boolean, default=False)
    equipment: Mapped[str | None] = mapped_column(String(400), nullable=True)  # CSV: "tv,wifi,whiteboard"

    reservations = relationship("Reservation", back_populates="room", cascade="all, delete-orphan", lazy="noload")


class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    start_utc: Mapped[DateTime] = mapped_column(DateTime(timezone=True), index=True)
    end_utc: Mapped[DateTime] = mapped_column(DateTime(timezone=True), index=True)
    user_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    user_email: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    room = relationship("Room", back_populates="reservations")
