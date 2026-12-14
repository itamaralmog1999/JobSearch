from pathlib import Path
import re
import zipfile
from xml.etree import ElementTree

try:
    import docx
except ImportError:
    docx = None

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None


def extract_txt(path):
    try:
        return path.read_text(encoding="utf-8"), []
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8-sig", errors="replace"), []


def extract_pdf(path):
    if PdfReader is None:
        return "אין תמיכה בקובצי PDF עד להתקנת pypdf.", []
    reader = PdfReader(str(path))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    links = []
    for page in reader.pages:
        annotations = page.get("/Annots") or []
        for annotation in annotations:
            obj = annotation.get_object()
            action = obj.get("/A")
            uri = action.get("/URI") if action else None
            if uri:
                links.append(str(uri))
    links.extend(re.findall(r"https?://[^\s<>)]+", text, re.I))
    return text, links


def extract_docx(path):
    if docx is None:
        return "אין תמיכה בקובצי DOCX עד להתקנת python-docx.", []
    document = docx.Document(str(path))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    links = []
    namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    relationship_namespace = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

    with zipfile.ZipFile(str(path)) as archive:
        rels = ElementTree.fromstring(archive.read("word/_rels/document.xml.rels"))
        targets = {}
        for relation in rels:
            if relation.attrib.get("Target"):
                targets[relation.attrib["Id"]] = relation.attrib["Target"]

        root = ElementTree.fromstring(archive.read("word/document.xml"))
        for paragraph in root.iter(namespace + "p"):
            for hyperlink in paragraph.iter(namespace + "hyperlink"):
                target_id = hyperlink.attrib.get(relationship_namespace + "id")
                if target_id in targets:
                    links.append(targets[target_id])

    return text, links


def extract_resume(path):
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return extract_txt(path)
    if suffix == ".pdf":
        return extract_pdf(path)
    if suffix == ".docx":
        return extract_docx(path)
    return "", []
