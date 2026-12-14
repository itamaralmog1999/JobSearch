import re


PROJECT_RECIPES = {
    "Python": {
        "he": ("מנוע חילוץ קורות חיים", "בנה Pipeline שמעלה קובץ PDF, extracts sections, מזהה מיומנויות, ומייצר JSON מסודר עם נתיבים להשכלה וניסיון."),
        "en": ("CV Evidence Pipeline", "Build a Python pipeline that uploads a PDF, extracts CV sections, identifies skills, and produces structured JSON with education and experience sources."),
    },
    "FastAPI": {
        "he": ("JobMatch API", "בנה API ל־FastAPI שמקבל קורות חיים ומשרה, מחשב התאמה, מחזיר מיומנויות חסרות ומספק תיעוד Swagger."),
        "en": ("JobMatch API", "Build a FastAPI service that accepts a CV and job description, calculates match score, and returns missing skills with Swagger documentation."),
    },
    "SQL": {
        "he": ("מעקב מועמדויות ואנליטיקה", "תכנן SQLite/PostgreSQL למשרות ומועמדויות; הפק שאילתות לשיעור תגובה, זמן למשרה וסטטוס לפי חודש."),
        "en": ("Application Analytics", "Design SQLite/PostgreSQL schemas for jobs and applications; query response rate, time-to-application, and monthly status trends."),
    },
    "MySQL": {
        "he": ("מאגר תפקידים ומיומנויות", "בנה מודל MySQL למשרות, מיומנויות, חברות ומועמדויות; כלול אינדקסים למילות מפתח ותוצאות שאילתות."),
        "en": ("Jobs and Skills Database", "Build a MySQL model for jobs, skills, companies, and applications; include search indexes and measured query plans."),
    },
    "React": {
        "he": ("Job Search Dashboard", "בנה ממשק React עם פילטרים למשרות, גרפים למועמדויות, טיוטת קורות חיים וחיבור למסד נתונים."),
        "en": ("Job Search Dashboard", "Build a React dashboard with job filters, application charts, CV drafts, and database integration."),
    },
    "Vue.js": {
        "he": ("עורך קורות חיים Vue", "בנה עורך Vue.js שמציג פסקאות לפי section, מאפשר גרירה, תצוגה מקדימה וייצוא PDF."),
        "en": ("Vue CV Editor", "Build a Vue.js CV editor with section cards, drag ordering, live preview, and PDF export."),
    },
    "Node.js": {
        "he": ("Job Import Service", "בנה שירות Node.js שמייבא משרות מאתרים או קבצים, מנרמל שדות ומתריע על מועמדות כפולה."),
        "en": ("Job Import Service", "Build a Node.js service that imports jobs from feeds or files, normalizes fields, and prevents duplicate applications."),
    },
    "Docker": {
        "he": ("פריסת JobSearch מקומית", "ארוז את Flask, מסד הנתונים וכלי חילוץ בקונטיינרים; הוסף health check, נפח קבוע ופקודות הרצה."),
        "en": ("JobSearch Container Deployment", "Containerize Flask, the database, and CV extraction tools; add health checks, persistent volumes, and run scripts."),
    },
    "Git": {
        "he": ("ריפו JobSearch תיעודי", "ארגן את הפרויקט ב־branches, Pull Requests, תיאור Issues, CI וביטולטין שחרור לכל גרסת מוצר."),
        "en": ("Documented JobSearch Repository", "Organize the project with branches, Pull Requests, Issues, CI, and release tagging."),
    },
    "JavaScript": {
        "he": ("מתאם משרה וקורות חיים", "בנה מסך JavaScript שמדגיש מילות מפתח במשרה מול ראיות בקורות חיים ומציג פערי מיומנות."),
        "en": ("Job-to-CV Highlighter", "Build a JavaScript screen that matches job keywords to CV evidence and highlights skill gaps."),
    },
    "C++": {
        "he": ("סורק CV מבוסס Parser", "בנה כלי C++ שמצליב טקסט, שומר section tree וממיר מחרוזות למבנה נתונים עם בדיקות יחידה."),
        "en": ("C++ CV Parser", "Build a C++ parser that indexes CV text, creates a section tree, and converts it into structured records with unit tests."),
    },
    "C": {
        "he": ("סריקה מהירה ל־CV", "בנה כלי C לקריאת קובצי טקסט, ספירת מילות מפתח והפקת דוח JSON בממשק CLI."),
        "en": ("Fast CV Text Scanner", "Build a C CLI that reads text CVs, counts keywords, and writes a structured JSON report."),
    },
    "Linux": {
        "he": ("אוטומציה לעיבוד קורות חיים", "בנה סקריפטי Linux שמפעילים סריקה, בדיקות, Backup ו־logs בעבודה מתוזמנת."),
        "en": ("CV Processing Automation", "Create Linux scripts that run CV scans, tests, backups, and logs on a scheduled job."),
    },
    "RESTful APIs": {
        "he": ("JobSearch REST Backend", "בנה API עם קורות חיים, משרות, מועמדויות, הרשאות, pagination וטסטי אינטגרציה."),
        "en": ("JobSearch REST Backend", "Build an API for CVs, jobs, applications, authorization, pagination, and integration tests."),
    },
    "GitHub": {
        "he": ("תיק עבודות מקורות החיים", "הכן ריפו מסודר לפרויקטי CV עם README, צילום מסך, demo, טסטים והצגה של השפעה מדידה."),
        "en": ("Evidence-Based Project Portfolio", "Create a polished GitHub repository for a CV-related project with README, demo, tests, and measurable impact."),
    },
    "CI/CD": {
        "he": ("Pipeline לבדיקות וסריקות קורות חיים", "הגדר GitHub Actions שמריץ טסטים, כותב קובץ סריקה ומפרסם Docker או GitHub Pages."),
        "en": ("CV Scanner CI/CD Pipeline", "Configure GitHub Actions to run tests, generate CV analysis artifacts, and publish Docker images or GitHub Pages."),
    },
    "Deep Learning": {
        "he": ("משויך משרה ל־CV", "בנה מודל embedding שמקשר תיאור משרה לשורות קורות חיים; השווה BM25 ו־cosine similarity ותעד ה־precision."),
        "en": ("Job-to-CV Deep Matcher", "Build an embedding model that links job descriptions to CV lines; compare BM25 and cosine similarity and report precision."),
    },
    "Machine Learning": {
        "he": ("חיזוי שלב מועמדות", "בנה מודל מסווג שמנבא שלב מועמדות מתכונות משרה וקורות חיים, עם validation ו־feature importance."),
        "en": ("Application Stage Predictor", "Build a classifier that predicts application stage from job and CV features with validation and feature importance."),
    },
    "Android Studio": {
        "he": ("אפליקציית מעקב מועמדות", "בנה אפליקציית Android שמרכזת משרות, סטטוסי מועמדות, תזכורות וגרסת קורות חיים לכל משרה."),
        "en": ("Android Application Tracker", "Build an Android app for jobs, application statuses, reminders, and one CV version per role."),
    },
    "Agile": {
        "he": ("שימוש Agile בפרויקט JobSearch", "נהל לוח סקרים עם אפיקים, Review, timebox וכלי מדידה של throughput וסיום משימות."),
        "en": ("Agile JobSearch Delivery", "Run the JobSearch project through sprints with reviews, timeboxes, and measured throughput."),
    },
}


def unique(values):
    return list(dict.fromkeys(value for value in values if value))


def find_skill_evidence(sections, skills, language):
    evidence_rows = []
    project_language = "en" if language == "en" else "he"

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
            recipe = PROJECT_RECIPES.get(skill)
            if recipe:
                project_title, suggestion = recipe[project_language]
            else:
                project_title = (
                    f"{skill} Evidence Project"
                    if language == "en"
                    else f"פרויקט להוכחת {skill}"
                )
                suggestion = (
                    f"Build a complete {skill} feature inside the JobSearch app, with tests, usage data, and a documented result."
                    if language == "en"
                    else f"בנה תכונת {skill} מלאה בתוך אפליקציית JobSearch, עם טסטים, נתוני שימוש ותוצאה מתועדת."
                )
        else:
            project_title = ""
            suggestion = ""

        evidence_rows.append({
            "skill": skill,
            "status": status,
            "sections": sections_used,
            "evidence": evidence,
            "warning": warning,
            "project_title": project_title if status in {"moderate", "missing"} else "",
            "suggested_project": suggestion,
        })

    return evidence_rows
