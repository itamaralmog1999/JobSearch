import hashlib
import json
from pathlib import Path


def normalized_text(text):
    return "\n".join(
        " ".join(line.lower().split())
        for line in text.splitlines()
        if line.strip()
    )


def content_hash(text):
    normalized = normalized_text(text).encode("utf-8")
    return hashlib.sha256(normalized).hexdigest()


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class DuplicateManager:
    def __init__(self, base_dir):
        self.base_dir = Path(base_dir)
        self.manifest_path = self.base_dir / "resume_manifest.json"
        self.records = self.load()

    def load(self):
        if not self.manifest_path.exists():
            return []
        try:
            return json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []

    def find_duplicate(self, text_hash):
        for record in self.records:
            if record["text_hash"] == text_hash:
                return record
        return None

    def register(self, original_name, stored_name, text_hash, file_hash_value):
        existing = self.find_duplicate(text_hash)
        if existing:
            return existing
        record = {
            "original_name": original_name,
            "stored_name": stored_name,
            "text_hash": text_hash,
            "file_hash": file_hash_value,
        }
        self.records.append(record)
        self.save()
        return record

    def save(self):
        self.manifest_path.write_text(
            json.dumps(self.records, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
