import re
from pathlib import Path

from jobsearch.database import db
from jobsearch.models.models_resume import Resume
from jobsearch.models.models_skills import ResumeSkill, Skill, SkillEvidence


def unique(values):
    return list(dict.fromkeys(value for value in values if value))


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


def get_section(version, names):
    for section in sorted(version.sections, key=lambda item: item.sort_order):
        if section.section_type in names:
            return section
    return None


def evidence_matches_selected(skill, evidence, selected_names):
    if skill["name"] not in selected_names:
        return False
    return bool(evidence)


def extract_project_blocks(section, selected_names):
    if not section:
        return []

    lines = section.content_json
    blocks = []
    current = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current:
                blocks.append(current)
                current = []
            continue
        if stripped.startswith(("•", "-", "*")):
            current.append(stripped)
        elif current and current[-1].startswith(("•", "-", "*")):
            current.append(stripped)
        else:
            if current:
                blocks.append(current)
            current = [stripped]
    if current:
        blocks.append(current)

    selected_lower = {name.lower() for name in selected_names}
    relevant = []
    for block in blocks:
        block_text = " ".join(block).lower()
        if any(name in block_text for name in selected_lower):
            relevant.append(block)
    return relevant


def extract_relevant_experience(section, selected_names):
    if not section:
        return []
    selected_lower = {name.lower() for name in selected_names}
    relevant = []
    for line in section.content_json:
        stripped = line.strip()
        if not stripped:
            continue
        if any(name in stripped.lower() for name in selected_lower):
            relevant.append(stripped)
    return relevant


def build_profile(resume, selected, job_title, job_description, experience_lines, project_blocks):
    language = resume.language
    names = [item["name"] for item in selected]
    skill_text = ", ".join(names)
    role_text = f"Target: {job_title}. " if job_title else ""

    if language == "he":
        role_text = f"יעוד לתפקיד: {job_title}. " if job_title else ""
        if experience_lines:
            return role_text + "פרופיל מקצועי מבוסס ניסיון מוכח ב-" + skill_text + ": " + " ".join(experience_lines[:3])
        if project_blocks:
            return role_text + "פרופיל מקצועי מבוסס פרויקטים ב-" + skill_text + ": " + " ".join(project_blocks[0][:3])
        return role_text + "פרופיל מקצועי המתמקד ב-" + skill_text + " כפי המופיע בקורות החיים."

    if experience_lines:
        return role_text + "Professional profile with demonstrated experience in " + skill_text + ": " + " ".join(experience_lines[:3])
    if project_blocks:
        return role_text + "Professional profile supported by projects in " + skill_text + ": " + " ".join(project_blocks[0][:3])
    return role_text + "Professional profile focused on " + skill_text + " as documented in the CV."


def calculate_match(keywords, selected_names):
    selected_lower = {name.lower() for name in selected_names}
    matched = [keyword for keyword in keywords if keyword in selected_lower]
    missing = [keyword for keyword in keywords if keyword not in selected_lower]
    return {
        "matched": unique(matched),
        "missing": unique(missing)[:12],
        "score": round((len(unique(matched)) / len(unique(keywords)) * 100), 1) if keywords else 0,
    }


def build_tailored_content(resume, version, skills, selected_names, job_title, job_description):
    language = resume.language
    selected = [
        skill for skill in skills
        if skill["name"] in selected_names
    ]
    keywords = normalized_keywords(job_description)
    match = calculate_match(keywords, selected_names)

    experience_section = get_section(
        version,
        {"Professional Experience", "ניסיון מקצועי"},
    )
    project_section = get_section(
        version,
        {"Personal Projects", "פרויקטים אישיים"},
    )
    experience_lines = extract_relevant_experience(experience_section, selected_names)
    project_blocks = extract_project_blocks(project_section, selected_names)
    profile_text = build_profile(
        resume,
        selected,
        job_title,
        job_description,
        experience_lines,
        project_blocks,
    )

    evidence_lines = []
    evidence_sections = []
    for skill in selected:
        for evidence in skill["evidence"]:
            evidence_text = f"- {evidence['section']}: {evidence['text']}"
            evidence_lines.append(evidence_text)
            evidence_sections.append(evidence["section"])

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
        "Profile" if language == "en" else "פרופיל",
        "-" * (7 if language == "en" else 6),
        profile_text,
        "",
        skills_heading,
        ", ".join(item["name"] for item in selected) if selected else (
            "לא נבחרו מיומנויות" if language == "he" else "No skills selected"
        ),
        "",
        "Job match:" if language == "en" else "התאמה למשרה:",
        f"{match['score']}%",
    ]

    if match["missing"]:
        lines.extend([
            "",
            "Missing job keywords:" if language == "en" else "מילות מפתח שלא נבחרו:",
            ", ".join(match["missing"]),
        ])

    if evidence_lines:
        lines.extend(["", evidence_heading, *evidence_lines])

    if experience_lines:
        title = "Professional Experience" if language == "en" else "ניסיון מקצועי"
        lines.extend(["", title, "-" * len(title), *experience_lines])

    if project_blocks:
        title = "Personal Projects" if language == "en" else "פרויקטים אישיים"
        lines.append("")
        lines.append(title)
        lines.append("-" * len(title))
        for block in project_blocks:
            lines.extend(block)
            lines.append("")

    education_section = get_section(version, {"Education", "השכלה"})
    if education_section:
        title = education_section.title
        lines.extend(["", title, "-" * len(title), *education_section.content_json])

    languages_section = get_section(version, {"Languages", "שפות"})
    if languages_section:
        title = languages_section.title
        lines.extend(["", title, "-" * len(title), *languages_section.content_json])

    return "\n".join(lines)


def save_tailored_resume(owner, language, content):
    output_dir = Path(__file__).resolve().parents[2] / "data" / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"tailored_resume_{language}.txt"
    path = output_dir / filename
    path.write_text(content, encoding="utf-8")
    return path
