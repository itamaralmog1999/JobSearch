from pathlib import Path

from flask import Flask, render_template, request, send_from_directory
from werkzeug.utils import secure_filename
from resume_analyzer import analyze_resume
from resume_extractor import extract_resume


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "output"
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def write_analysis(filename, analysis):
    def list_lines(key):
        values = analysis[key]
        return [f"- {value}" for value in values] if values else ["- לא נמצאו"]

    lines = [
        f"מסמך מקור: {filename}",
        f"מספר מילים: {analysis['word_count']}",
        "",
        "שורות ראשונות/שם אפשרי:",
        *[f"- {value}" for value in analysis["possible_names"]],
        "",
        "כתובות דוא\"ל:",
        *list_lines("emails"),
        "",
        "מספרי טלפון:",
        *list_lines("phones"),
        "",
        "קישורים:",
        *list_lines("urls"),
        "",
        "מיומנויות מזוהות:",
        *list_lines("skills"),
        "",
        "שפות מזוהות:",
        *list_lines("languages"),
        "",
        "השכלה:",
        *list_lines("education"),
        "",
        "שורות ניסיון/תעסוקה:",
        *list_lines("experience"),
        "",
        "תוכן מלא:",
        analysis["full_text"],
    ]
    output_path = OUTPUT_DIR / f"{Path(filename).stem}_analysis.txt"
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


@app.route("/", methods=["GET", "POST"])
def index():
    analysis = None
    error = None
    output_filename = None

    if request.method == "POST":
        file = request.files.get("resume")
        if not file or not file.filename:
            error = "יש לבחור קובץ קורות חיים."
        elif not allowed_file(file.filename):
            error = "הקובץ חייב להיות PDF, DOCX או TXT."
        else:
            filename = secure_filename(file.filename)
            upload_path = UPLOAD_DIR / filename
            file.save(upload_path)
            text, extracted_links = extract_resume(upload_path)
            if not text.strip():
                error = "לא הצלחנו לקרוא טקסט מהקובץ."
            else:
                analysis = analyze_resume(text, extracted_links)
                output_path = write_analysis(filename, analysis)
                output_filename = output_path.name

    return render_template(
        "index.html",
        analysis=analysis,
        error=error,
        output_filename=output_filename,
    )


@app.route("/output/<path:filename>")
def download(filename):
    return send_from_directory(OUTPUT_DIR, filename, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)
