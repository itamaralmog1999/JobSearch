import re
from jobsearch.resume.resume_profile import find_name, find_technical_skills, find_soft_skills, infer_roles
from jobsearch.resume.resume_dates import find_dates, extract_dated_entries
from jobsearch.resume.skill_evidence import find_skill_evidence


SKILLS = [
    "Python", "JavaScript", "TypeScript", "React", "Node.js", "SQL",
    "Docker", "Kubernetes", "AWS", "Azure", "Git", "Flask", "Django",
    "HTML", "CSS", "C#", "Java", "C++", "Linux", "REST", "API",
    "PostgreSQL", "MongoDB", "GitHub", "Power BI", "Tableau",
]
LANGUAGES = [
    "English", "Hebrew", "עברית", "אנגלית", "Arabic", "ערבית",
    "Spanish", "French", "German",
]


def unique(items):
    return list(dict.fromkeys(item.strip() for item in items if item and item.strip()))


def find_emails(text):
    pattern = r"\b[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Z0-9-]+(?:\.[A-Z0-9-]+)*\.[A-Z]{2,}\b"
    return unique(re.findall(pattern, text, re.I))


def find_phones(text):
    patterns = [
        r"\+\d{1,3}[\s.-]?\d{2,4}[\s.-]?\d{3}[\s.-]?\d{3,4}",
        r"(?:\b972[-\s]?)?0?5\d[-\s]?\d{3}[-\s]?\d{4}",
        r"\b0[23489][-\s]?\d{7}\b",
    ]
    candidates = []
    for pattern in patterns:
        candidates.extend(re.findall(pattern, text))
    phones = []
    for candidate in candidates:
        digits = re.sub(r"\D", "", candidate)
        if 9 <= len(digits) <= 12:
            phones.append(candidate.strip())

    # Some Hebrew PDFs reverse or separate the Israeli mobile number.
    prefixes = re.findall(r"(?<!\d)(0?5\d)(?!\d)", text)
    seven_digit_numbers = re.findall(r"(?<!\d)(\d{7})(?!\d)", text)
    contact_window = "\n".join(text.splitlines()[:12])
    for prefix in prefixes:
        for suffix in seven_digit_numbers:
            distance = abs(contact_window.find(prefix) - contact_window.find(suffix))
            if distance <= 100:
                phones.append(f"{prefix}-{suffix}")
    return unique(phones)


def find_links(text, extracted_links=None):
    explicit = re.findall(
        r"https?://[^\s<>\])]+|(?:www\.)?(?:linkedin|github)\.com(?:/[^\s<>\])]*)?",
        text,
        re.I,
    )
    values = list(explicit) + list(extracted_links or [])
    normalized = []
    for value in values:
        value = value.strip().rstrip(".,;")
        if "|" in value:
            value = value.split("|", 1)[0].strip()
        if value.lower().startswith("www."):
            value = "https://" + value
        elif re.match(r"^[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?:/.*)?$", value, re.I):
            value = "https://" + value
        normalized.append(value)
    return unique(normalized)


def find_education(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    degrees = re.compile(r"\b(B\.?Sc|M\.?Sc|B\.?A|M\.?A|MBA|Ph\.?D|תואר|BACHELOR|MASTER)\b", re.I)
    institutions = re.compile(r"(university|college|מכללה|אוניברסיטה|טכניון|המכללה)", re.I)
    return unique([
        line for line in lines
        if degrees.search(line) or institutions.search(line)
    ])


def find_experience(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    experience = re.compile(r"(experience|work history|employment|ניסיון|תעסוקה|עבודה)", re.I)
    return unique([line for line in lines if experience.search(line)])[:10]


SECTION_NAMES = (
    ("Profile", "פרופיל", ("profile", "פרופיל")),
    ("Education", "השכלה", ("education", "השכלה")),
    ("Professional Experience", "ניסיון מקצועי", ("professional experience", "ניסיון מקצועי")),
    ("Technologies", "טכנולוגיות ויכולות", ("technologies", "technologies (hands-on experience)", "טכנולוגיות")),
    ("Personal Projects", "פרויקטים אישיים", ("personal projects", "פרויקטים אישיים")),
    ("Languages", "שפות", ("languages", "שפות")),
)


def detect_language(text):
    hebrew_characters = len(re.findall(r"[א-ת]", text))
    return "he" if hebrew_characters > len(re.findall(r"[A-Za-z]", text)) * 0.25 else "en"


def split_resume_sections(text):
    sections = []
    language = detect_language(text)
    initial_name = "מידע ראשוני" if language == "he" else "Contact Information"
    current_name = initial_name
    current_lines = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if current_lines:
                current_lines.append("")
            continue

        matched_name = None
        normalized = line.lower().rstrip(":")
        for english_name, hebrew_name, keywords in SECTION_NAMES:
            if any(normalized == keyword or normalized.startswith(keyword) for keyword in keywords):
                matched_name = hebrew_name if language == "he" else english_name
                break

        if matched_name:
            if current_lines:
                sections.append({"name": current_name, "lines": clean_section_lines(current_lines)})
            current_name = matched_name
            current_lines = []
            continue

        current_lines.append(line)

    if current_lines:
        sections.append({"name": current_name, "lines": clean_section_lines(current_lines)})
    return sections


def clean_section_lines(lines):
    cleaned = []
    for line in lines:
        if line == "" and cleaned and cleaned[-1] != "":
            cleaned.append("")
        elif line:
            cleaned.append(line)
    while cleaned and cleaned[-1] == "":
        cleaned.pop()
    return cleaned


def build_summary(text, analysis):
    language = detect_language(text)
    skills = analysis["skills"]
    education_lines = analysis["education"]
    sections = {section["name"]: section["lines"] for section in analysis["sections"]}
    project_lines = sections.get("פרויקטים אישיים" if language == "he" else "Personal Projects", [])
    experience_lines = sections.get("ניסיון מקצועי" if language == "he" else "Professional Experience", [])

    if language == "he":
        summary = ["סיכום מקצועי"]
        profile = sections.get("פרופיל", [])
        if profile:
            summary.append(" ".join(profile[:3]))
        summary.append(
            "תחומי ידע: "
            + (", ".join(skills) if skills else "לא זוהו במדויק מיומנויות מתוך הקובץ")
        )
        if analysis["soft_skills"]:
            summary.append("מיומנויות רכות: " + ", ".join(analysis["soft_skills"]))
        if analysis["roles"]:
            summary.append("תפקידים מזוהים: " + " | ".join(analysis["roles"]))
        if education_lines:
            summary.append("השכלה שהופיעה בקורות החיים: " + " | ".join(education_lines[:4]))
        if experience_lines:
            summary.append("ניסיון מקצועי: " + " | ".join(experience_lines[:3]))
        if project_lines:
            summary.append("פרויקטים אישיים: " + " | ".join(project_lines[:4]))
        return summary

    summary = ["Professional Summary"]
    profile = sections.get("Profile", [])
    if profile:
        summary.append(" ".join(profile[:3]))
    summary.append(
        "Areas of knowledge: "
        + (", ".join(skills) if skills else "No skills could be identified reliably")
    )
    if analysis["soft_skills"]:
        summary.append("Soft skills: " + ", ".join(analysis["soft_skills"]))
    if analysis["roles"]:
        summary.append("Identified roles: " + " | ".join(analysis["roles"]))
    if education_lines:
        summary.append("Education from the CV: " + " | ".join(education_lines[:4]))
    if experience_lines:
        summary.append("Professional experience: " + " | ".join(experience_lines[:3]))
    if project_lines:
        summary.append("Personal projects: " + " | ".join(project_lines[:4]))
    return summary


def analyze_resume(text, extracted_links=None):
    clean_lines = [line.strip() for line in text.splitlines() if line.strip()]
    language = detect_language(text)
    technical_skills = find_technical_skills(text)
    soft_skills = find_soft_skills(text)
    analysis = {
        "possible_names": [find_name(text, language)],
        "emails": find_emails(text),
        "phones": find_phones(text),
        "urls": find_links(text, extracted_links),
        "skills": technical_skills,
        "technical_skills": technical_skills,
        "soft_skills": soft_skills,
        "roles": infer_roles(text),
        "dates": find_dates(text),
        "dated_education": extract_dated_entries(text, "Education" if language == "en" else "השכלה"),
        "dated_experience": extract_dated_entries(
            text,
            "Professional Experience" if language == "en" else "ניסיון מקצועי",
        ),
        "languages": [language for language in LANGUAGES if re.search(rf"(?<![A-Za-z]){re.escape(language)}(?![A-Za-z])", text, re.I)],
        "education": find_education(text),
        "experience": find_experience(text),
        "sections": split_resume_sections(text),
        "word_count": len(re.findall(r"\b[\w@.-]+\b", text, re.UNICODE)),
        "full_text": text.strip(),
        "language": language,
    }
    all_skills = unique(technical_skills + soft_skills)
    analysis["skill_evidence"] = find_skill_evidence(
        analysis["sections"],
        all_skills,
        language,
    )
    analysis["summary"] = build_summary(text, analysis)
    return analysis
