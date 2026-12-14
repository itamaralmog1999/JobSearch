import re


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
    candidates = re.findall(
        r"(?:\+972[-\s]*|972[-\s]*|0)?"
        r"(?:"
        r"0?5\d[-\s]?\d{3}[-\s]?\d{4}"
        r"|0[23489][-\s]?\d{7}"
        r"|[2-9]\d[-\s]?\d{3}[-\s]?\d{4}"
        r"|7\d[-\s]?\d{3}[-\s]?\d{4}"
        r")",
        text,
    )
    phones = []
    for candidate in candidates:
        digits = re.sub(r"\D", "", candidate)
        if 9 <= len(digits) <= 12:
            phones.append(candidate.strip())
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


def analyze_resume(text, extracted_links=None):
    clean_lines = [line.strip() for line in text.splitlines() if line.strip()]
    return {
        "possible_names": clean_lines[:3],
        "emails": find_emails(text),
        "phones": find_phones(text),
        "urls": find_links(text, extracted_links),
        "skills": [skill for skill in SKILLS if re.search(rf"(?<![A-Za-z]){re.escape(skill)}(?![A-Za-z])", text, re.I)],
        "languages": [language for language in LANGUAGES if re.search(rf"(?<![A-Za-z]){re.escape(language)}(?![A-Za-z])", text, re.I)],
        "education": find_education(text),
        "experience": find_experience(text),
        "word_count": len(re.findall(r"\b[\w@.-]+\b", text, re.UNICODE)),
        "full_text": text.strip(),
    }
