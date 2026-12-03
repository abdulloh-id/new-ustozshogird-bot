# src/new_ustozshogird_bot/models.py
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id = Column(BigInteger, primary_key=True)  # Telegram ID
    language = Column(String(10), default="uz")
    is_banned = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Profile(Base):
    __tablename__ = "profiles"
    user_id = Column(BigInteger, ForeignKey("users.id"), primary_key=True)
    # Stores: name, age, techs, telegram, phones, region, occupation, contact_hours
    data = Column(JSONB)

class CompanyProfile(Base):
    __tablename__ = "company_profiles"
    user_id = Column(BigInteger, ForeignKey("users.id"), primary_key=True)
    # Stores: Idora, Mas'ul, phones, region
    data = Column(JSONB)

class Post(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id"))
    direction = Column(String(50))  # e.g., 'ish_joyi', 'sherik'
    target_channel = Column(String(100))
    # Snapshot of profile + per-post fields (Narxi, Maqsad, etc.)
    data = Column(JSONB)

    # Statuses: pending, approved, scheduled, published, rejected, discarded
    status = Column(String(20), default="pending", index=True)

    is_internship = Column(Boolean, default=False)
    priority = Column(Integer, default=0)
    under_16 = Column(Boolean, default=False)

    suggested_channel = Column(String(100))
    routing_reason = Column(String(255))

    scheduled_at = Column(DateTime)
    published_at = Column(DateTime)
    channel_msg_id = Column(BigInteger)

    slot_id = Column(Integer, ForeignKey("slots.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

class Slot(Base):
    __tablename__ = "slots"
    id = Column(Integer, primary_key=True, autoincrement=True)
    channel = Column(String(100))
    slot_time = Column(DateTime)
    capacity = Column(Integer, default=1) # 1 normally, 2 on busy days, unlimited at 21:00
    created_at = Column(DateTime, default=datetime.utcnow)

class Technology(Base):
    __tablename__ = "technologies"
    id = Column(Integer, primary_key=True, autoincrement=True)
    canonical_name = Column(String(100), unique=True)
    aliases = Column(JSONB) # List of strings for suggestions

class TechUnknownLog(Base):
    __tablename__ = "tech_unknown_log"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True)
    count = Column(Integer, default=1)

class Admin(Base):
    __tablename__ = "admins"
    user_id = Column(BigInteger, ForeignKey("users.id"), primary_key=True)
