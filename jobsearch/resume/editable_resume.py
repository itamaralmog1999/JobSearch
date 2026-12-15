import re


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

    selected_lines = [
        skill["name"] for skill in selected
    ] or selected_names

    selected_lower = {name.lower() for name in selected_names}
    experience_lines = []
    if experience:
        for line in split_lines(experience):
            if (
                len(line) >= 25
                and any(name in line.lower() for name in selected_lower)
                and not re.match(r"^[\s]*[A-Za-z].*Experience", line, re.I)
            ):
                experience_lines.append(line)

    project_lines = []
    if projects:
        source_lines = split_lines(projects)
        for index, line in enumerate(source_lines):
            if len(line) < 12:
                continue
            has_skill = any(name in line.lower() for name in selected_lower)
            is_bullet = line.startswith(("•", "-", "*"))
            if has_skill and not is_bullet:
                project_lines.append(line)
                for following in source_lines[index + 1:index + 4]:
                    if following.startswith(("•", "-", "*")):
                        project_lines.append(following)
                    elif not following.strip():
                        continue
                    else:
                        break

    sections = [
        {
            "title": "פרופיל" if language == "he" else "Profile",
            "paragraphs": [profile_text] if profile_text else [],
        },
        {
            "title": "מיומנויות" if language == "he" else "Skills",
            "paragraphs": [", ".join(selected_lines)],
        },
        {
            "title": "ניסיון מקצועי" if language == "he" else "Professional Experience",
            "paragraphs": experience_lines,
        },
        {
            "title": "פרויקטים אישיים" if language == "he" else "Personal Projects",
            "paragraphs": project_lines,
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
