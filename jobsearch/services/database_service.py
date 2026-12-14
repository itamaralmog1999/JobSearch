from sqlalchemy.exc import IntegrityError

from jobsearch.database import db
from jobsearch.models.models import User
from jobsearch.models.models_resume import Resume, ResumeSection, ResumeVersion
from jobsearch.models.models_skills import ResumeSkill, Skill, SkillEvidence


def get_local_owner():
    owner = User.query.filter_by(email="local@jobsearch").first()
    if owner:
        return owner
    owner = User(name="Local Owner", email="local@jobsearch")
    db.session.add(owner)
    db.session.commit()
    return owner


def get_or_create_skill(name, category):
    normalized = " ".join(name.lower().split())
    skill = Skill.query.filter_by(normalized_name=normalized).first()
    if skill:
        return skill
    skill = Skill(name=name, normalized_name=normalized, category=category)
    db.session.add(skill)
    db.session.flush()
    return skill


def persist_resume_analysis(original_filename, stored_path, text_hash, analysis, output_path):
    owner = get_local_owner()
    existing = Resume.query.filter_by(owner_id=owner.id, text_hash=text_hash).first()
    if existing:
        return existing

    resume = Resume(
        owner_id=owner.id,
        name=analysis["possible_names"][0],
        language=analysis["language"],
        source_filename=original_filename,
        stored_path=stored_path,
        text_hash=text_hash,
        analysis_json={
            "emails": analysis["emails"],
            "phones": analysis["phones"],
            "urls": analysis["urls"],
            "dates": analysis["dates"],
            "roles": analysis["roles"],
            "languages": analysis["languages"],
            "summary": analysis["summary"],
        },
    )
    db.session.add(resume)
    db.session.flush()

    version = ResumeVersion(
        resume_id=resume.id,
        label="Original",
        language=analysis["language"],
        content_json=analysis,
        is_original=True,
        is_active=True,
        exported_path=output_path,
    )
    db.session.add(version)
    db.session.flush()

    for index, section in enumerate(analysis["sections"]):
        db.session.add(ResumeSection(
            version_id=version.id,
            section_type=section["name"],
            title=section["name"],
            content_json=section["lines"],
            sort_order=index,
        ))

    for item in analysis["skill_evidence"]:
        category = "soft" if item["skill"] in analysis["soft_skills"] else "technical"
        skill = get_or_create_skill(item["skill"], category)
        resume_skill = ResumeSkill(
            resume_version_id=version.id,
            skill_id=skill.id,
            proficiency="unknown",
            evidence_status=item["status"],
        )
        db.session.add(resume_skill)
        db.session.flush()
        for source in item["evidence"]:
            db.session.add(SkillEvidence(
                resume_skill_id=resume_skill.id,
                source_section=source["section"],
                source_text=source["text"],
                status=item["status"],
                suggested_project_title=item["project_title"] or None,
                suggested_project_description=item["suggested_project"] or None,
            ))

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return Resume.query.filter_by(owner_id=owner.id, text_hash=text_hash).first()
    return resume
