def build_editable_sections(resume, version, skills, selected_names, job_title, job_description):
    language = resume.language
    selected = [skill for skill in skills if skill["name"] in selected_names]

    def find_section(names):
        for section in sorted(version.sections, key=lambda item: item.sort_order):
            if section.section_type in names:
                return section
        return None

    def split_lines(section):
        if not section:
            return []
        return [line.strip() for line in section.content_json if line.strip()]

    profile = find_section({"Profile", "פרופיל"})
    experience = find_section({"Professional Experience", "ניסיון מקצועי"})
    projects = find_section({"Personal Projects", "פרויקטים אישיים"})
    education = find_section({"Education", "השכלה"})
    languages = find_section({"Languages", "שפות"})

    profile_text = ""
    if profile:
        profile_text = " ".join(split_lines(profile)[:3])
    if not profile_text:
        if language == "he":
            profile_text = "פרופיל מקצועי המתמקד ב-" + ", ".join(selected_names)
        else:
            profile_text = "Professional profile focused on " + ", ".join(selected_names)

    if job_title:
        if language == "he":
            profile_text = f"מחפש תפקיד {job_title}. " + profile_text
        else:
            profile_text = f"Target role: {job_title}. " + profile_text

    selected_lines = [
        skill["name"] for skill in selected
    ] or selected_names

    selected_lower = {name.lower() for name in selected_names}
    experience_lines = []
    if experience:
        for line in split_lines(experience):
            if any(name in line.lower() for name in selected_lower):
                experience_lines.append(line)

    project_lines = []
    if projects:
        project_lines = split_lines(projects)
        project_lines = [
            line for line in project_lines
            if any(name in line.lower() for name in selected_lower)
        ]

    sections = [
        {
            "title": "פרופיל" if language == "he" else "Profile",
            "paragraphs": [profile_text],
        },
        {
            "title": "מיומנויות" if language == "he" else "Skills",
            "paragraphs": [", ".join(selected_lines)],
        },
        {
            "title": "ניסיון מקצועי" if language == "he" else "Professional Experience",
            "paragraphs": experience_lines or (
                ["הוסף תיאור ניסיון רלוונטי במיוחד לתפקיד."] if language == "he"
                else ["Add a specific, factual experience paragraph relevant to this role."]
            ),
        },
        {
            "title": "פרויקטים אישיים" if language == "he" else "Personal Projects",
            "paragraphs": project_lines or (
                ["הוסף פרויקט שמדגים מיומנויות שנבחרו בקוד ובתוצרים מדידים."]
                if language == "he"
                else ["Add a project that demonstrates selected skills with code and measurable outcomes."]
            ),
        },
        {
            "title": "השכלה" if language == "he" else "Education",
            "paragraphs": split_lines(education),
        },
        {
            "title": "שפות" if language == "he" else "Languages",
            "paragraphs": split_lines(languages),
        },
    ]
    return [section for section in sections if section["paragraphs"]]
