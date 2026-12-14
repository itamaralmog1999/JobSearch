import re


PROJECT_EXAMPLES = {
    "Python": "בנה צינור עיבוד נתונים ב-Python עם בדיקות אוטומטיות, לוגים ו-CLI.",
    "FastAPI": "בנה REST API ל־FastAPI עם אימות, מסד נתונים, טסטים ותיעוד Swagger.",
    "React": "בנה דשבורד React מחובר ל־API עם טפסים, ניהול מצב וטסטים.",
    "Vue.js": "בנה אפליקציית Vue.js עם ניווט, מצב גלובלי וקריאות API.",
    "Node.js": "בנה שירות Node.js עם Express, מסד נתונים ולוגים.",
    "SQL": "בנה חישוב דוחות SQL, אינדקסים ומיגרציות עם ערכי מדידה.",
    "Docker": "העבר שירות Docker ממחשב local ל־Compose עם CI וריפרו.",
    "Kubernetes": "פרוס שירות ב-Kubernetes והוסף probes, משאבים ורולינג-דיפלוימנט.",
    "Git": "נהל פרויקט Git ענפי, Pull Requests, CI וגרסאות מתויגות.",
    "C++": "בנה כלי C++ ברמת Low-Level עם בדיקות יחידה וניהול זיכרון.",
    "Java": "בנה אפליקציית Java/Android מלאה עם אחסון והרשאות.",
    "RESTful APIs": "בנה API מאובטח עם הרשאות, pagination, Rate Limit וטסטים.",
    "JavaScript": "בנה אפליקציית JavaScript עם טסטים, Web APIs וארכיטקטורה מודולרית.",
    "C++": "בנה שירות C++ לנתונים גולמים עם התנהגות concurrent וטסטי ביצועים.",
    "C": "בנה כלי C low-level עם טיפול בשגיאות, דגלים CLI ובדיקות זיכרון.",
    "Linux": "הכן פרויקט Linux עם סקריפטי shell, systemd והפעלה אוטומטית.",
    "MySQL": "בנה מערכת MySQL עם מודל נורמליזציה, migrations והשוואת ביצועים.",
    "Vue.js": "בנה אפליקציית Vue.js עם routing, composables, טפסים וטסטים.",
}

PROJECT_EXAMPLES_EN = {
    "Python": "Build a Python data-processing pipeline with automated tests, logs, and a CLI.",
    "FastAPI": "Build a FastAPI REST API with authentication, a database, tests, and Swagger docs.",
    "React": "Build a React dashboard connected to an API with forms, state management, and tests.",
    "Vue.js": "Build a Vue.js application with routing, shared state, and API integration.",
    "Node.js": "Build a Node.js service with Express, a database, and structured logging.",
    "SQL": "Build SQL reports, indexes, and migrations with measurable query improvements.",
    "Docker": "Containerize a service with Docker Compose and CI automation.",
    "Kubernetes": "Deploy a service to Kubernetes with probes, resource limits, and rolling updates.",
    "Git": "Manage a Git project with branches, Pull Requests, CI, and tagged releases.",
    "C++": "Build a C++ low-level utility with unit tests and explicit memory management.",
    "Java": "Build a complete Java/Android application with secure storage and permissions.",
    "RESTful APIs": "Build a secure REST API with authorization, pagination, rate limiting, and tests.",
    "JavaScript": "Build a modular JavaScript application using Web APIs and automated tests.",
    "C++": "Build a C++ data utility with concurrency, unit tests, and benchmark results.",
    "C": "Build a low-level C utility with CLI flags, robust error handling, and memory checks.",
    "Linux": "Set up a Linux project with shell automation, systemd, logs, and deployment scripts.",
    "MySQL": "Build a MySQL system with normalized models, migrations, and query benchmarks.",
    "Vue.js": "Build a Vue.js app with routing, composables, forms, and automated tests.",
}


def unique(values):
    return list(dict.fromkeys(value for value in values if value))


def find_skill_evidence(sections, skills, language):
    evidence_rows = []
    examples = PROJECT_EXAMPLES_EN if language == "en" else PROJECT_EXAMPLES

    for skill in skills:
        evidence = []
        for section in sections:
            section_name = section["name"]
            for line in section["lines"]:
                if re.search(rf"(?<![A-Za-zא-ת]){re.escape(skill)}(?![A-Za-zא-ת])", line, re.I):
                    evidence.append({"section": section_name, "text": line})

        sections_used = unique([item["section"] for item in evidence])
        experience_sections = {"Professional Experience", "Personal Projects", "ניסיון מקצועי", "פרויקטים אישיים"}
        meaningful = [
            item for item in evidence
            if item["section"] in experience_sections
            and len(item["text"].strip()) >= 25
        ]

        if meaningful:
            status = "strong"
            warning = ""
        elif evidence and sections_used:
            status = "moderate"
            warning = (
                "Add a measurable result or a specific use case."
                if language == "en"
                else "הוסף תוצאה מדידה או שימוש קונקרטי."
            )
        else:
            status = "missing"
            warning = (
                "No evidence found. Add a project or work example."
                if language == "en"
                else "לא נמצאה הוכחה בקורות החיים. הוסף פרויקט או דוגמת עבודה."
            )

        if status in {"moderate", "missing"}:
            suggestion = examples.get(
                skill,
                examples.get(
                    "Python",
                    "Build a complete project that demonstrates this skill with code, tests, and a result.",
                ),
            )
        else:
            suggestion = ""

        evidence_rows.append({
            "skill": skill,
            "status": status,
            "sections": sections_used,
            "evidence": evidence,
            "warning": warning,
            "suggested_project": suggestion,
        })

    return evidence_rows
