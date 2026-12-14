import re


TECHNICAL_SKILLS = [
    "Python", "JavaScript", "TypeScript", "React", "Node.js", "FastAPI",
    "SQL", "MySQL", "PostgreSQL", "MongoDB", "Docker", "Kubernetes",
    "AWS", "Azure", "Git", "GitHub", "Flask", "Django", "HTML", "CSS",
    "C#", "Java", "C++", "C", "Linux", "Windows", "Unix", "REST",
    "RESTful APIs", "Android Studio", "DXF", "Machine Learning",
    "Deep Learning", "Power BI", "Tableau", "Vue.js", "Agile", "CI/CD",
]

SOFT_SKILLS = [
    "Communication", "Teamwork", "Leadership", "Problem Solving",
    "Analytical Thinking", "Time Management", "Adaptability",
    "Collaboration", "Attention to Detail", "Self-motivated",
    "תקשורת", "עבודת צוות", "מנהיגות", "פתרון בעיות",
    "חשיבה אנליטית", "ניהול זמן", "יכולת הסתגלות",
    "שיתוף פעולה", "ארגון", "למידה עצמית",
]


def unique(values):
    return list(dict.fromkeys(value.strip() for value in values if value.strip()))


def find_name(text, language):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines[:8]:
        cleaned = re.sub(r"[\|\t,;]+.*$", "", line).strip()
        if "@" in cleaned:
            continue
        if re.search(r"https?://|github\.com|linkedin\.com|\d{7,}", cleaned, re.I):
            continue
        if language == "en":
            words = re.findall(r"[A-Za-z][A-Za-z.'-]*", cleaned)
            if 2 <= len(words) <= 5:
                return " ".join(words[:5])
        else:
            words = re.findall(r"[א-ת][א-ת'\"-]*", cleaned)
            if 2 <= len(words) <= 5:
                return " ".join(words[:5])
    return lines[0][:80] if lines else "לא ידוע"


def find_technical_skills(text):
    found = []
    for skill in TECHNICAL_SKILLS:
        pattern = rf"(?<![A-Za-zא-ת]){re.escape(skill)}(?![A-Za-zא-ת])"
        if re.search(pattern, text, re.I):
            found.append(skill)
    return unique(found)


def find_soft_skills(text):
    found = []
    for skill in SOFT_SKILLS:
        pattern = rf"(?<![A-Za-zא-ת]){re.escape(skill)}(?![A-Za-zא-ת])"
        if re.search(pattern, text, re.I):
            found.append(skill)
    return unique(found)


def infer_roles(text):
    roles = []
    patterns = [
        r"(?i)\b(Software Developer|Backend Developer|Full[- ]Stack Developer|"
        r"Data Scientist|DevOps Engineer|Project Manager)[^|\n]*",
        r"(מפתח(?:ת)? [^|\n]+|מהנדס(?:ת)? [^|\n]+)",
    ]
    for pattern in patterns:
        roles.extend(re.findall(pattern, text))
    return unique([role.strip() for role in roles if len(role.strip()) < 100])[:10]
