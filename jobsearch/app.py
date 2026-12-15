from pathlib import Path
import re

from flask import Flask, jsonify, render_template, request, send_file, send_from_directory
from werkzeug.utils import secure_filename
from jobsearch.resume.resume_analyzer import analyze_resume
from jobsearch.resume.resume_extractor import extract_resume
from jobsearch.services.duplicate_manager import DuplicateManager, content_hash, file_hash
from jobsearch.database import configure_database
import jobsearch.models
import jobsearch.models.models_resume
import jobsearch.models.models_jobs
import jobsearch.models.models_skills
from jobsearch.services.database_service import get_local_owner, persist_resume_analysis
from jobsearch.database import db
from jobsearch.models.models_resume import Resume
from jobsearch.models.models_skills import ResumeSkill, Skill, SkillEvidence
from jobsearch.models.models_resume import ResumeSection, ResumeVersion
from jobsearch.resume.resume_builder import (
    build_tailored_content,
    get_available_skills,
    save_tailored_resume,
)
from jobsearch.resume.editable_resume import build_editable_sections
from jobsearch.resume.pdf_export import export_resume_pdf
from jobsearch.resume.pdf_export import count_pdf_pages


BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
OUTPUT_DIR = BASE_DIR / "data" / "output"
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "web" / "templates"),
    static_folder=str(BASE_DIR / "web" / "static"),
    instance_path=str(BASE_DIR / "data" / "instance"),
)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
configure_database(app)
duplicate_manager = DuplicateManager(UPLOAD_DIR)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def write_analysis(filename, analysis):
    def list_lines(key):
        values = analysis[key]
        empty = "- Not found" if analysis["language"] == "en" else "- לא נמצאו"
        return [f"- {value}" for value in values] if values else [empty]

    he = analysis["language"] == "he"
    labels = {
        "title": "סיכום קורות חיים" if he else "Resume Summary",
        "source": "מסמך מקור" if he else "Source document",
        "words": "מספר מילים" if he else "Word count",
        "contact": "פרטי קשר" if he else "Contact Information",
        "name": "שם" if he else "Name",
        "email": "דוא\"ל" if he else "Email",
        "phone": "טלפון" if he else "Phone",
        "links": "קישורים" if he else "Links",
        "paragraphs": "פסקאות הקורות חיים" if he else "Resume Paragraphs",
    }

    lines = [
        "=" * 48,
        labels["title"],
        "=" * 48,
        f"{labels['source']}: {filename}",
        f"{labels['words']}: {analysis['word_count']}",
        "",
        "סיכום" if he else "Summary",
        "-" * 48,
        *analysis["summary"],
        "",
        labels["contact"],
        "-" * 48,
        f"{labels['name']}:",
        *[f"- {value}" for value in analysis["possible_names"]],
        "",
        f"{labels['email']}:",
        *list_lines("emails"),
        "",
        f"{labels['phone']}:",
        *list_lines("phones"),
        "",
        f"{labels['links']}:",
        *list_lines("urls"),
        "",
        "Technical Skills:" if not he else "מיומנויות טכניות:",
        *[f"- {skill}" for skill in analysis["technical_skills"]],
        "",
        "Soft Skills:" if not he else "מיומנויות רכות:",
        *[f"- {skill}" for skill in analysis["soft_skills"]],
        "",
        "Dates:" if not he else "תאריכים:",
        *[f"- {date}" for date in analysis["dates"]],
        "",
        "Roles:" if not he else "תפקידים:",
        *[f"- {role}" for role in analysis["roles"]],
        "",
        "Skill Evidence:" if not he else "הוכחות ליכולות:",
        *[
            "\n".join([
                f"- {item['skill']}: {item['status']}",
                *[f"  מקור: {source['section']} — {source['text']}" for source in item["evidence"]],
                *(["  הערה: " + item["warning"]] if item["warning"] else []),
                *(["  פרויקט מומלץ: " + item["project_title"]] if item["project_title"] else []),
                *(["  מה לבנות: " + item["suggested_project"]] if item["suggested_project"] else []),
            ])
            for item in analysis["skill_evidence"]
        ],
        "",
        "",
        labels["paragraphs"],
        "=" * 48,
    ]
    for section in analysis["sections"]:
        lines.extend(["", section["name"], "-" * len(section["name"])])
        lines.extend(section["lines"])
    output_path = OUTPUT_DIR / f"{Path(filename).stem}_analysis.txt"
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def get_recent_skill_groups():
    owner = get_local_owner()
    grouped = {"he": None, "en": None}

    for language in grouped:
        resume = (
            Resume.query.filter_by(owner_id=owner.id, language=language)
            .filter(Resume.deleted_at.is_(None))
            .order_by(Resume.updated_at.desc())
            .first()
        )
        if not resume or not resume.versions:
            continue

        version = next((item for item in resume.versions if item.is_active), resume.versions[0])
        skill_rows = (
            db.session.query(Skill, ResumeSkill, SkillEvidence)
            .join(ResumeSkill, ResumeSkill.skill_id == Skill.id)
            .outerjoin(SkillEvidence, SkillEvidence.resume_skill_id == ResumeSkill.id)
            .filter(ResumeSkill.resume_version_id == version.id)
            .order_by(Skill.category.desc(), Skill.name.asc())
            .all()
        )

        skills = []
        seen = set()
        for skill, resume_skill, evidence in skill_rows:
            if skill.normalized_name in seen:
                continue
            seen.add(skill.normalized_name)
            skills.append({
                "name": skill.name,
                "category": skill.category,
                "status": resume_skill.evidence_status,
            })

        grouped[language] = {
            "resume": resume,
            "technical": [item for item in skills if item["category"] == "technical"],
            "soft": [item for item in skills if item["category"] == "soft"],
        }
    return grouped


@app.route("/")
def home():
    skill_groups = get_recent_skill_groups()
    return render_template("home.html", skill_groups=skill_groups)


@app.route("/scanner", methods=["GET", "POST"])
def scanner():
    analysis = None
    error = None
    output_filename = None
    duplicate = None

    if request.method == "POST":
        file = request.files.get("resume")
        if not file or not file.filename:
            error = "יש לבחור קובץ קורות חיים."
        elif not allowed_file(file.filename):
            error = "הקובץ חייב להיות PDF, DOCX או TXT."
        else:
            filename = secure_filename(file.filename)
            upload_path = UPLOAD_DIR / filename
            file.save(upload_path)
            text, extracted_links = extract_resume(upload_path)
            if not text.strip():
                error = "לא הצלחנו לקרוא טקסט מהקובץ."
            else:
                analysis = analyze_resume(text, extracted_links)
                text_hash = content_hash(text)
                duplicate = duplicate_manager.find_duplicate(text_hash)
                duplicate_manager.register(
                    filename,
                    filename,
                    text_hash,
                    file_hash(upload_path),
                )
                if duplicate:
                    upload_path.unlink(missing_ok=True)
                output_path = write_analysis(filename, analysis)
                output_filename = output_path.name
                persist_resume_analysis(
                    original_filename=filename,
                    stored_path=str(upload_path),
                    text_hash=text_hash,
                    analysis=analysis,
                    output_path=str(output_path),
                )

    return render_template(
        "scanner.html",
        analysis=analysis,
        error=error,
        output_filename=output_filename,
        duplicate=duplicate,
    )


@app.route("/builder", methods=["GET", "POST"])
def resume_builder():
    owner = get_local_owner()
    language = request.values.get("language", "he")
    if language not in {"he", "en"}:
        language = "he"

    resume, version, skills = get_available_skills(owner, language)
    selected_names = request.values.getlist("skills")
    job_title = request.values.get("job_title", "").strip()
    job_description = request.values.get("job_description", "").strip()
    tailored_content = None
    output_filename = None
    error = None
    editable_sections = []

    if not resume:
        error = (
            "No matching resume was found. Upload an English or Hebrew CV first."
            if language == "en"
            else "לא נמצאו קורות חיים בשפה זו. העלו קובץ בעברית או באנגלית תחילה."
        )
    elif request.method == "POST":
        if not selected_names:
            error = (
                "Select at least one skill."
                if language == "en"
                else "בחרו לפחות מיומנות אחת."
            )
        else:
            tailored_content = build_tailored_content(
                resume,
                version,
                skills,
                selected_names,
                job_title,
                job_description,
            )
            output_path = save_tailored_resume(owner, language, tailored_content)
            output_filename = output_path.name
            editable_sections = build_editable_sections(
                resume,
                version,
                skills,
                selected_names,
                job_title,
                job_description,
            )

            tailored_version = ResumeVersion(
                resume_id=resume.id,
                label=f"Tailored: {job_title}" if language == "en" else f"מותאם: {job_title}",
                language=language,
                content_json={
                    "job_title": job_title,
                    "job_description": job_description,
                    "selected_skills": selected_names,
                    "tailored_content": tailored_content,
                },
                is_original=False,
                is_active=True,
                exported_path=str(output_path),
            )
            db.session.add(tailored_version)
            db.session.flush()

            for index, section_name in enumerate(
                ["Selected Skills", "Evidence", "Source Sections"]
                if language == "en"
                else ["מיומנויות נבחרות", "ראיות", "סעיפי מקור"]
            ):
                db.session.add(ResumeSection(
                    version_id=tailored_version.id,
                    section_type=section_name,
                    title=section_name,
                    content_json=(
                        selected_names if index == 0
                        else tailored_content.splitlines()
                    ),
                    sort_order=index,
                ))
            db.session.commit()

    return render_template(
        "builder.html",
        language=language,
        resume=resume,
        skills=skills,
        selected_names=selected_names,
        job_title=job_title,
        job_description=job_description,
        tailored_content=tailored_content,
        output_filename=output_filename,
        error=error,
        editable_sections=editable_sections,
    )


@app.route("/output/<path:filename>")
def download(filename):
    return send_from_directory(OUTPUT_DIR, filename, as_attachment=True)


@app.route("/api/resumes")
def list_resumes():
    owner = get_local_owner()
    items = [
        {
            "id": resume.id,
            "name": resume.name,
            "language": resume.language,
            "source_filename": resume.source_filename,
            "created_at": resume.created_at.isoformat(),
            "versions": len(resume.versions),
        }
        for resume in owner.resumes
        if resume.deleted_at is None
    ]
    return jsonify(items)


def parse_builder_form():
    language = request.form.get("language", "he")
    name = request.form.get("resume_name", "").strip()
    if not name:
        name = "איתמר אלמוג" if language == "he" else "ITAMAR ALMOG"

    section_indexes = sorted({
        int(key.rsplit("_", 1)[1])
        for key in request.form.keys()
        if re.fullmatch(r"section_title_\d+", key)
    })
    sections = []
    for index in section_indexes:
        title = request.form.get(f"section_title_{index}", "").strip()
        paragraph_indexes = sorted({
            int(key.rsplit("_", 1)[1])
            for key in request.form.keys()
            if re.fullmatch(rf"section_text_{index}_\d+", key)
        })
        paragraphs = [
            request.form.get(f"section_text_{index}_{paragraph_index}", "").strip()
            for paragraph_index in paragraph_indexes
        ]
        paragraphs = [paragraph for paragraph in paragraphs if paragraph]
        if title and paragraphs:
            sections.append({"title": title, "paragraphs": paragraphs})

    if not sections:
        sections = [{
            "title": "פרופיל" if language == "he" else "Profile",
            "paragraphs": ["לא נוצרו פסקאות לעריכה." if language == "he" else "No editable paragraphs were created."],
        }]

    contact = {
        "email": request.form.get("contact_email", "").strip(),
        "phone": request.form.get("contact_phone", "").strip(),
        "links": request.form.get("contact_links", "").strip(),
    }
    return language, name, sections, contact


@app.route("/builder/page-count", methods=["POST"])
def builder_page_count():
    language, name, sections, contact = parse_builder_form()
    estimate_path = OUTPUT_DIR / "page_estimate.pdf"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        export_resume_pdf(estimate_path, language, name, sections, contact)
        pages = count_pdf_pages(estimate_path)
    except ValueError:
        pages = 2
    return jsonify({
        "ok": pages == 1,
        "pages": pages,
        "message": (
            "The resume fits on one page."
            if pages == 1 and language == "en"
            else "הקורות חיים בגודל עמוד אחד."
            if pages == 1
            else "The resume exceeds one page."
            if language == "en"
            else "הקורות חיים ארוכים מעמוד אחד."
        ),
    })


@app.route("/builder/pdf", methods=["POST"])
def builder_pdf():
    language, name, sections, contact = parse_builder_form()
    output_dir = OUTPUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"tailored_resume_{language}_edited.pdf"
    estimate_path = output_dir / "page_estimate.pdf"
    try:
        export_resume_pdf(estimate_path, language, name, sections, contact)
        pages = count_pdf_pages(estimate_path)
    except ValueError:
        pages = 2

    if pages != 1:
        return jsonify({
            "ok": False,
            "pages": pages,
            "message": (
                "The PDF would exceed one page. Shorten or remove paragraphs."
                if language == "en"
                else "הקובץ יגלוש לעמוד נוסף. קצרו או הסירו פסקאות."
            ),
        }), 422

    export_resume_pdf(output_path, language, name, sections, contact)

    owner = get_local_owner()
    resume = (
        Resume.query.filter_by(owner_id=owner.id, language=language)
        .filter(Resume.deleted_at.is_(None))
        .order_by(Resume.updated_at.desc())
        .first()
    )
    if resume:
        tailored_version = ResumeVersion(
            resume_id=resume.id,
            label="Edited PDF: " + name,
            language=language,
            content_json={
                "name": name,
                "language": language,
                "sections": sections,
                "export_format": "pdf",
            },
            is_original=False,
            is_active=True,
            exported_path=str(output_path),
        )
        db.session.add(tailored_version)
        db.session.commit()

    return send_file(
        output_path,
        as_attachment=True,
        download_name=output_path.name,
        mimetype="application/pdf",
    )


if __name__ == "__main__":
    app.run(debug=True)
