import re


MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3,
    "march": 3, "apr": 4, "april": 4, "may": 5, "jun": 6,
    "june": 6, "jul": 7, "july": 7, "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9, "oct": 10, "october": 10,
    "nov": 11, "november": 11, "dec": 12, "december": 12,
}

DATE_PATTERN = re.compile(
    r"(?i)\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|"
    r"jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|"
    r"nov(?:ember)?|dec(?:ember)?)[ -]?\d{4}\b|\b\d{4}\b"
)


def find_dates(text):
    return list(dict.fromkeys(match.strip() for match in DATE_PATTERN.findall(text)))


def extract_dated_entries(text, section_name):
    entries = []
    section_started = False
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if re.search(rf"(?i)^{re.escape(section_name)}\s*:?", line):
            section_started = True
            continue
        if section_started:
            if re.match(r"(?i)^(profile|education|professional experience|technologies|personal projects|השכלה|ניסיון מקצועי|טכנולוגיות|פרויקטים אישיים)\s*:", line):
                break
            if line and DATE_PATTERN.search(line):
                entries.append(line)
    return entries
