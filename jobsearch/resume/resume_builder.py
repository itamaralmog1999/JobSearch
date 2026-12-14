import re
from pathlib import Path

from jobsearch.database import db
from jobsearch.models.models_resume import Resume
from jobsearch.models.models_skills import ResumeSkill, Skill, SkillEvidence


def get_latest_resume(owner, language):
    return (
        Resume.query.filter_by(owner_id=owner.id, language=language)
        .filter(Resume.deleted_at.is_(None))
        .order_by(Resume.updated_at.desc())
        .first()
    )


def get_active_version(resume):
    if not resume or not resume.versions:
        return None
    return next((version for version in resume.versions if version.is_active), resume.versions[0])


def get_available_skills(owner, language):
    resume = get_latest_resume(owner, language)
    version = get_active_version(resume)
    if not version:
        return resume, version, []

    rows = (
        db.session.query(Skill, ResumeSkill)
        .join(ResumeSkill, ResumeSkill.skill_id == Skill.id)
        .filter(ResumeSkill.resume_version_id == version.id)
        .order_by(Skill.category.desc(), Skill.name.asc())
        .all()
    )

    skills = []
    seen = set()
    for skill, resume_skill in rows:
        if skill.normalized_name in seen:
            continue
        seen.add(skill.normalized_name)
        evidence_rows = SkillEvidence.query.filter_by(
            resume_skill_id=resume_skill.id
        ).all()
        skills.append({
            "name": skill.name,
            "category": skill.category,
            "status": resume_skill.evidence_status,
            "evidence": [
                {
                    "section": evidence.source_section,
                    "text": evidence.source_text,
                }
                for evidence in evidence_rows
            ],
            "project_title": evidence_rows[0].suggested_project_title if evidence_rows else "",
        })
    return resume, version, skills


def normalized_keywords(text):
    if not text:
        return []
    words = re.findall(r"[A-Za-zא-ת][A-Za-zא-ת+#.\-]{1,}", text)
    stop_words = {"and", "the", "with", "for", "experience", "work", "job", "role"}
    return list(dict.fromkeys(
        word.lower() for word in words
        if word.lower() not in stop_words and len(word) > 2
    ))


def build_tailored_content(resume, version, skills, selected_names, job_title, job_description):
    language = resume.language
    selected = [
        skill for skill in skills
        if skill["name"] in selected_names
    ]
    selected_names_set = {item["name"].lower() for item in selected}

    evidence_lines = []
    for skill in selected:
        for evidence in skill["evidence"]:
            evidence_lines.append(
                f"- {evidence['section']}: {evidence['text']}"
            )

    keywords = normalized_keywords(job_description)
    matching_selected = [
        skill["name"] for skill in selected
        if skill["name"].lower() in [keyword for keyword in keywords]
    ]

    if language == "he":
        heading = "קורות חיים מותאמים"
        role = f"יעוד לתפקיד: {job_title}" if job_title else "גרסה מותאמת למשרה"
        skills_heading = "מיומנויות רלוונטיות"
        evidence_heading = "ניסיון והוכחות"
    else:
        heading = "Tailored Resume"
        role = f"Target role: {job_title}" if job_title else "Job-tailored version"
        skills_heading = "Relevant Skills"
        evidence_heading = "Experience and Evidence"

    lines = [
        heading,
        "=" * 40,
        role,
        "",
        skills_heading,
        ", ".join(item["name"] for item in selected) if selected else (
            "לא נבחרו מיומנויות" if language == "he" else "No skills selected"
        ),
    ]

    if evidence_lines:
        lines.extend(["", evidence_heading, *evidence_lines])

    if keywords:
        lines.extend([
            "",
            "Job keywords:" if language == "en" else "מילות מפתח מהמשרה:",
            ", ".join(keywords[:30]),
        ])

    if selected and matching_selected:
        lines.extend([
            "",
            "Direct matches:" if language == "en" else "התאמות ישירות:",
            ", ".join(matching_selected),
        ])

    for section in sorted(version.sections, key=lambda item: item.sort_order):
        if section.section_type in {"Technologies", "טכנולוגיות ויכולות"}:
            continue
        lines.extend(["", section.title, "-" * len(section.title)])
        lines.extend(section.content_json)

    return "\n".join(lines)


def save_tailored_resume(owner, language, content):
    output_dir = Path(__file__).resolve().parents[2] / "data" / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"tailored_resume_{language}.txt"
    path = output_dir / filename
    path.write_text(content, encoding="utf-8")
    return path
