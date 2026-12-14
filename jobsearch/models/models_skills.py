from datetime import datetime

from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from jobsearch.database import db
from jobsearch.models.models import utc_now, uuid_value


class Skill(db.Model):
    __tablename__ = "skills"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_value)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(20), nullable=False)


class ResumeSkill(db.Model):
    __tablename__ = "resume_skills"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_value)
    resume_version_id: Mapped[str] = mapped_column(
        ForeignKey("resume_versions.id", ondelete="CASCADE"), index=True
    )
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    proficiency: Mapped[str] = mapped_column(String(20), nullable=False, default="unknown")
    evidence_status: Mapped[str] = mapped_column(String(20), nullable=False, default="missing")

    __table_args__ = (
        UniqueConstraint("resume_version_id", "skill_id", name="uq_resume_skill"),
    )


class SkillEvidence(db.Model):
    __tablename__ = "skill_evidence"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_value)
    resume_skill_id: Mapped[str] = mapped_column(
        ForeignKey("resume_skills.id", ondelete="CASCADE"), index=True
    )
    source_section: Mapped[str] = mapped_column(String(80), nullable=False)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_page: Mapped[int | None] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    suggested_project_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    suggested_project_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utc_now, nullable=False)
