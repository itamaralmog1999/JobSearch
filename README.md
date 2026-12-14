# JobSearch

מינימום ראשון לפרויקט חיפוש עבודה:

- העלאת קורות חיים בפורמטים PDF, DOCX או TXT
- חילוץ טקסט ותוכן ראשוני
- זיהוי כתובות דוא"ל, טלפונים, קישורים, מיומנויות ושפות
- יצירת קובץ טקסט עם התוצאות והתוכן שחולץ
- זיהוי מספרי פלאפון ישראליים ובינלאומיים
- חילוץ קישורים מקבצי PDF ו-DOCX, כולל יעדי היפר-קישור
- זיהוי מיומנויות, שפות, השכלה ושורות ניסיון ראשוניות
- ניתוח מיומנויות טכניות ורכות
- זיהוי שמות, תאריכים ותפקידים מבניים
- מניעת העלאת קורות חיים כפולים לפי התוכן
- ראיות לכל מיומנות לפי הפסקה, הסעיף ומידת ההוכחה
- אזהרה ופרויקט מומלץ למיומנות שאין לה עדות מפורשת
- המלצות פרויקט ספציפיות לפי טכנולוגיה, למשל JobMatch API, JobSearch Dashboard ו-CI/CD Pipeline

## מבנה הקוד

- `app.py`: מסלולי Flask ויצירת דף התוצאות
- `resume_extractor.py`: חילוץ טקסט מקבצי TXT, PDF ו-DOCX
- `resume_analyzer.py`: זיהוי פרטים אישיים, מיומנויות, השכלה וקישורים
- `resume_profile.py`: מיומנויות טכניות ורכות וזיהוי שם ותפקידים
- `resume_dates.py`: חילוץ תאריכים ורשומות מתוארכות
- `duplicate_manager.py`: מניעת שכפול העלאות על בסיס hash תכני
- `tests/test_app.py`: בדיקות המודולים והממשק

## הרצה מקומית

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py app.py
```

פתח בדפדפן: `http://127.0.0.1:5000`

## בדיקות

```powershell
py -m pytest
```

## מסד נתונים

- SQLite מקומי: `instance/jobsearch.db`
- PostgreSQL: הגדירו `DATABASE_URL=postgresql://...`
- עדכון המבנה:

```powershell
py -m flask --app app db upgrade
py -m flask --app app db migrate -m "Describe the schema change"
```

הסכמה מכסה משתמשים, קורות חיים, גרסאות, סעיפים, מיומנויות,
הוכחות מיומנויות, משרות, מועמדויות והיסטוריית סטטוסים.
