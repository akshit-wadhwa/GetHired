import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Opportunity(Base):
    __tablename__ = "opportunities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    canonical_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # INTERNSHIP | JOB | WALK_IN

    mca_eligible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    final_year_status: Mapped[str] = mapped_column(
        String(32), default="UNCLEAR", nullable=False, index=True
    )  # ELIGIBLE | UNCLEAR | NOT_ELIGIBLE

    location_type: Mapped[str] = mapped_column(
        String(32), default="ONSITE", nullable=False, index=True
    )  # REMOTE | HYBRID | ONSITE
    city_state: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, index=True)

    walkin_datetime: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    walkin_venue: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    experience_required: Mapped[str] = mapped_column(String(120), default="Fresher (0 yrs)", nullable=False)
    stipend_or_salary: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    stipend_min_inr: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    matched_skills: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    direct_apply_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_official_ats: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    primary_source: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    sources_seen: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    summary: Mapped[str] = mapped_column(Text, nullable=False)
    eligibility_reason: Mapped[str] = mapped_column(Text, nullable=False)
    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user_action: Mapped[Optional["UserAction"]] = relationship(
        "UserAction", back_populates="opportunity", uselist=False, cascade="all, delete-orphan"
    )
    referrals: Mapped[List["Referral"]] = relationship(
        "Referral", back_populates="opportunity", cascade="all, delete-orphan"
    )


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    collector_type: Mapped[str] = mapped_column(String(50), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    total_ingested: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class IngestionLog(Base):
    __tablename__ = "ingestion_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # SUCCESS | PARTIAL | ERROR
    raw_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stage1_passed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stage2_eligible: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    merged_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class UserAction(Base):
    __tablename__ = "user_actions"
    __table_args__ = (UniqueConstraint("opportunity_id", name="uq_user_action_opportunity"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    opportunity_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # SAVED | APPLIED | DISMISSED
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    opportunity: Mapped["Opportunity"] = relationship("Opportunity", back_populates="user_action")


class DeviceToken(Base):
    __tablename__ = "device_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    token: Mapped[str] = mapped_column(String(512), unique=True, nullable=False)
    platform: Mapped[str] = mapped_column(String(32), default="ANDROID", nullable=False)
    device_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ScraperConfig(Base):
    __tablename__ = "scraper_configs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    value_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Referral(Base):
    __tablename__ = "referrals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    opportunity_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    contact_name: Mapped[str] = mapped_column(String(200), nullable=False)
    profile_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    contact_type: Mapped[str] = mapped_column(String(32), nullable=False)  # ALUMNI | ENGINEER | RECRUITER
    status: Mapped[str] = mapped_column(
        String(32), default="TO_MESSAGE", nullable=False, index=True
    )  # TO_MESSAGE | SENT | REPLIED | REFERRED | GHOSTED
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    follow_up_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    opportunity: Mapped["Opportunity"] = relationship("Opportunity", back_populates="referrals")
