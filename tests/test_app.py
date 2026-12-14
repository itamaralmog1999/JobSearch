from app import allowed_file
from resume_analyzer import analyze_resume, find_phones, find_links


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
    assert "פרופיל" in names
    assert "השכלה" in names
    assert "ניסיון מקצועי" in names
    education = next(section for section in analysis["sections"] if section["name"] == "השכלה")
    assert education["lines"] == ["B.Sc. Computer Science."]
    assert all("Software engineer." not in line for line in education["lines"])
