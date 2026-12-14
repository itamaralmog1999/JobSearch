from app import allowed_file, app
from resume_analyzer import analyze_resume, detect_language, find_phones, find_links
from duplicate_manager import content_hash
from skill_evidence import find_skill_evidence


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
        response = client.get("/")
        assert 'lang="he"' in response.text
        assert 'dir="rtl"' in response.text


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
