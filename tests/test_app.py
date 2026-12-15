from app import allowed_file, app
from jobsearch.resume.resume_analyzer import analyze_resume, detect_language, find_phones, find_links
from jobsearch.services.duplicate_manager import content_hash
from jobsearch.resume.skill_evidence import find_skill_evidence
from jobsearch.database import db
from jobsearch.models.models_resume import Resume, ResumeVersion, ResumeSection
from jobsearch.models.models_skills import Skill, ResumeSkill, SkillEvidence
from jobsearch.services.database_service import persist_resume_analysis
from types import SimpleNamespace
from jobsearch.resume.resume_builder import (
    build_profile,
    build_tailored_content,
    calculate_match,
    extract_project_blocks,
)
from jobsearch.resume.editable_resume import build_editable_sections
from jobsearch.resume.pdf_export import split_contact_links
from io import BytesIO
from pypdf import PdfReader


def test_allowed_file_accepts_supported_extensions():
    assert allowed_file("resume.pdf")
    assert allowed_file("resume.docx")
    assert allowed_file("resume.txt")
    assert not allowed_file("resume.exe")


def test_analyze_resume_finds_contact_details_and_skills():
    text = """
    Itamar Almog
    itamar@example.com
    +972-50-123-4567
    Python, SQL, Git, React
    English and Hebrew
    """

    analysis = analyze_resume(text)

    assert "itamar@example.com" in analysis["emails"]
    assert "Python" in analysis["skills"]
    assert "SQL" in analysis["skills"]
    assert "English" in analysis["languages"]
    assert "Hebrew" in analysis["languages"]


def test_finds_israeli_mobile_numbers():
    assert "050-123-4567" in find_phones("Phone: 050-123-4567")
    assert "058-4071159" in find_phones("Mobile: 058-4071159")
    assert "+972-50-123-4567" in find_phones("Mobile: +972-50-123-4567")


def test_hyperlink_targets_are_preserved():
    text = "LinkedIn"
    links = find_links(text, ["https://www.linkedin.com/in/itamaralmog"])
    assert "https://www.linkedin.com/in/itamaralmog" in links
    assert "https://linkedin.com" in find_links("linkedin.com")


def test_hebrew_pdf_reordered_phone_parts_are_combined():
    text = "linkedin.com4071159 | mail@example.com | -058"
    assert "058-4071159" in find_phones(text)


def test_resume_sections_are_preserved():
    text = """
    Profile:
    Software engineer.

    Education:
    B.Sc. Computer Science.

    Professional Experience:
    Software Developer at Company.
    """
    analysis = analyze_resume(text)
    names = [section["name"] for section in analysis["sections"]]
    assert "Profile" in names
    assert "Education" in names
    assert "Professional Experience" in names
    education = next(section for section in analysis["sections"] if section["name"] == "Education")
    assert education["lines"] == ["B.Sc. Computer Science."]
    assert all("Software engineer." not in line for line in education["lines"])


def test_language_specific_analysis_labels_and_sections():
    english = analyze_resume("ITAMAR ALMOG\nProfile:\nPython developer.\nEducation:\nB.Sc.")
    hebrew = analyze_resume("איתמר אלמוג\nפרופיל:\nמפתח תוכנה.\nהשכלה:\nתואר.")
    assert english["language"] == "en"
    assert detect_language(english["full_text"]) == "en"
    assert english["summary"][0] == "Professional Summary"
    assert [section["name"] for section in english["sections"]] == [
        "Contact Information", "Profile", "Education"
    ]
    assert hebrew["language"] == "he"
    assert hebrew["summary"][0] == "סיכום מקצועי"


def test_template_direction_matches_resume_language():
    with app.test_client() as client:
        response = client.get("/scanner")
        assert 'lang="he"' in response.text
        assert 'dir="rtl"' in response.text


def test_home_page_links_to_scanner_and_skills():
    with app.test_client() as client:
        response = client.get("/")
        assert response.status_code == 200
        assert "/scanner" in response.text
        assert "כישורים" in response.text


def test_builder_route_and_language():
    with app.test_client() as client:
        english = client.get("/builder?language=en")
        hebrew = client.get("/builder?language=he")
        assert english.status_code == 200
        assert hebrew.status_code == 200
        assert "Resume Builder" in english.text
        assert "בונה קורות חיים" in hebrew.text


def test_builder_post_creates_editable_sections_without_template_error():
    with app.test_client() as client:
        response = client.post("/builder", data={
            "language": "en",
            "skills": ["Python", "FastAPI"],
            "job_title": "Backend Engineer",
            "job_description": "Python FastAPI REST API SQL",
        })
        assert response.status_code == 200
        assert "editable-sections" in response.text
        assert "section_title_" in response.text


def test_technical_soft_skill_dates_and_name_extraction():
    text = """
    Itamar Almog
    Software Developer | Python | FastAPI | Git
    Communication and teamwork are important.
    Education:
    Ariel University B.Sc. Computer Science Oct 2019 - Oct 2022
    """
    analysis = analyze_resume(text)
    assert analysis["possible_names"] == ["Itamar Almog"]
    assert "Python" in analysis["technical_skills"]
    assert "Communication" in analysis["soft_skills"]
    assert "Teamwork" in analysis["soft_skills"]
    assert len(analysis["dates"]) >= 1


def test_duplicate_hash_normalizes_whitespace():
    first = "Itamar Almog\nPython Developer"
    second = "  Itamar   Almog\n\nPython Developer"
    assert content_hash(first) == content_hash(second)


def test_skill_evidence_tracks_source_and_missing_proof():
    text = """
    ITAMAR ALMOG
    Technologies:
    Python, Docker
    Professional Experience:
    Developed a Python and FastAPI automation pipeline, achieving 80% automation.
    """
    analysis = analyze_resume(text)
    evidence = {row["skill"]: row for row in analysis["skill_evidence"]}
    assert evidence["Python"]["status"] == "strong"
    assert evidence["Docker"]["status"] == "moderate"
    assert evidence["Docker"]["suggested_project"]
    assert evidence["Docker"]["project_title"] == "JobSearch Container Deployment"


def test_mysql_gets_mysql_specific_project_not_python_fallback():
    analysis = analyze_resume("""
    ITAMAR ALMOG
    Technologies:
    MySQL
    """)
    evidence = {row["skill"]: row for row in analysis["skill_evidence"]}
    assert evidence["MySQL"]["project_title"] == "Jobs and Skills Database"
    assert "MySQL" in evidence["MySQL"]["suggested_project"]


def test_database_persists_resume_version_sections_and_skills():
    text = """
    Itamar Almog
    Profile:
    Backend developer with Python and SQL experience.
    Technologies:
    Python, SQL, Git
    """
    analysis = analyze_resume(text)
    with app.app_context():
        resume = persist_resume_analysis(
            original_filename="test_database.pdf",
            stored_path="uploads/test_database.pdf",
            text_hash=content_hash(text),
            analysis=analysis,
            output_path="output/test_database.txt",
        )
        assert resume is not None
        assert Resume.query.count() >= 1
        assert ResumeVersion.query.filter_by(resume_id=resume.id).count() >= 1
        assert ResumeSection.query.filter(
            ResumeSection.version_id == resume.versions[0].id
        ).count() >= 1
        assert ResumeSkill.query.filter(
            ResumeSkill.resume_version_id == resume.versions[0].id
        ).count() >= 1


def test_resume_api_returns_persisted_resume():
    with app.test_client() as client:
        response = client.get("/api/resumes")
        assert response.status_code == 200
        assert isinstance(response.get_json(), list)


def test_tailored_profile_uses_selected_skills_and_real_evidence():
    resume = SimpleNamespace(language="en")
    selected = [{"name": "Python"}]
    experience = ["Developed a Python automation pipeline, achieving 80% automation."]
    profile = build_profile(
        resume,
        selected,
        "Backend Engineer",
        "Python FastAPI SQL",
        experience,
        [],
    )
    assert "Python" in profile
    assert "80% automation" in profile


def test_project_blocks_only_include_selected_project_technology():
    section = SimpleNamespace(content_json=[
        "OrgChart System | C++, Linux",
        "• Built a custom chart structure.",
        "Basketball League | Python, SQL",
        "• Built a sports league simulator.",
    ])
    blocks = extract_project_blocks(section, ["Python"])
    assert len(blocks) == 1
    assert "Basketball League" in " ".join(blocks[0])


def test_job_match_score_is_calculated_from_selected_skills():
    match = calculate_match(["python", "fastapi", "docker"], ["Python", "FastAPI"])
    assert match["score"] == 66.7
    assert match["matched"] == ["python", "fastapi"]
    assert match["missing"] == ["docker"]


def test_editable_sections_are_split_for_resume_builder():
    resume = SimpleNamespace(language="en")
    version = SimpleNamespace(sections=[
        SimpleNamespace(
            section_type="Profile",
            sort_order=0,
            title="Profile",
            content_json=["Backend developer with Python experience."],
        ),
        SimpleNamespace(
            section_type="Professional Experience",
            sort_order=1,
            title="Professional Experience",
            content_json=["Software Developer | Python | 80% automation"],
        ),
    ])
    sections = build_editable_sections(
        resume,
        version,
        [{"name": "Python"}],
        ["Python"],
        "Backend Engineer",
        "Python FastAPI",
    )
    assert sections[0]["title"] == "Profile"
    assert "Python" in sections[0]["paragraphs"][0]
    assert any(section["title"] == "Professional Experience" for section in sections)


def test_pdf_export_route_returns_pdf():
    with app.test_client() as client:
        response = client.post("/builder/pdf", data={
            "language": "en",
            "resume_name": "Itamar Almog",
            "section_title_0": "Profile",
            "section_text_0_0": "Backend developer with Python experience.",
        })
        assert response.status_code == 200
        assert response.mimetype == "application/pdf"
        assert response.data.startswith(b"%PDF")


def test_page_count_route_reports_one_page_for_short_resume():
    with app.test_client() as client:
        response = client.post("/builder/page-count", data={
            "language": "en",
            "resume_name": "Itamar Almog",
            "contact_email": "itamar@example.com",
            "contact_phone": "058-4071159",
            "section_title_0": "Profile",
            "section_text_0_0": "Backend developer with Python and SQL experience.",
        })
        assert response.status_code == 200
        result = response.get_json()
        assert result["pages"] == 1
        assert result["ok"] is True


def test_page_count_route_rejects_overflow_before_pdf_download():
    paragraph = "Python backend development experience with measurable results. " * 120
    with app.test_client() as client:
        response = client.post("/builder/page-count", data={
            "language": "en",
            "resume_name": "Itamar Almog",
            "section_title_0": "Experience",
            "section_text_0_0": paragraph,
        })
        result = response.get_json()
        assert response.status_code == 200
        assert result["pages"] > 1
        assert result["ok"] is False

        pdf_response = client.post("/builder/pdf", data={
            "language": "en",
            "resume_name": "Itamar Almog",
            "section_title_0": "Experience",
            "section_text_0_0": paragraph,
        })
        assert pdf_response.status_code == 422


def test_editable_sections_do_not_invent_placeholder_project_or_experience():
    resume = SimpleNamespace(language="en")
    version = SimpleNamespace(sections=[
        SimpleNamespace(
            section_type="Profile",
            sort_order=0,
            title="Profile",
            content_json=["Backend developer with real Python experience."],
        ),
    ])
    sections = build_editable_sections(
        resume,
        version,
        [{"name": "Docker"}],
        ["Docker"],
        "Backend Engineer",
        "Docker",
    )
    experience = next((section for section in sections if section["title"] == "Professional Experience"), None)
    projects = next((section for section in sections if section["title"] == "Personal Projects"), None)
    assert experience is None
    assert projects is None


def test_profile_does_not_add_target_role_as_made_up_summary():
    resume = SimpleNamespace(language="en")
    version = SimpleNamespace(sections=[
        SimpleNamespace(
            section_type="Profile",
            sort_order=0,
            title="Profile",
            content_json=["Backend developer with SQL and Python experience."],
        ),
    ])
    sections = build_editable_sections(
        resume,
        version,
        [{"name": "Python"}],
        ["Python"],
        "Backend Engineer",
        "Python",
    )
    assert "Target role" not in sections[0]["paragraphs"][0]
    assert "Backend developer" in sections[0]["paragraphs"][0]


def test_contact_links_are_split_into_individual_hyperlinks():
    links = split_contact_links(
        "https://linkedin.com/in/itamar | https://github.com/itamaralmog\n"
        "https://github.com/itamaralmog"
    )
    assert links == [
        "https://linkedin.com/in/itamar",
        "https://github.com/itamaralmog",
    ]


def test_pdf_export_includes_only_selected_header_links():
    with app.test_client() as client:
        response = client.post("/builder/pdf", data={
            "language": "en",
            "resume_name": "Itamar Almog",
            "contact_links": ["https://github.com/itamaralmog"],
            "section_title_0": "Profile",
            "section_text_0_0": "Backend developer with Python experience.",
        })
        assert response.status_code == 200
        reader = PdfReader(BytesIO(response.data))
        annotations = []
        for page in reader.pages:
            for annotation in page.get("/Annots") or []:
                obj = annotation.get_object()
                action = obj.get("/A")
                uri = action.get("/URI") if action else None
                if uri:
                    annotations.append(str(uri))
        assert "https://github.com/itamaralmog" in annotations
        assert not any("linkedin" in link for link in annotations)
