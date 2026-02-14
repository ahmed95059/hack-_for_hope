import os
import re
import subprocess
import tempfile
import uuid
from pathlib import Path


def redact_text(raw: str, child_pseudo_code: str) -> str:
    text = raw
    text = re.sub(r"[\w\.-]+@[\w\.-]+", "[REDACTED_EMAIL]", text)
    text = re.sub(r"\+?\d[\d\s\-]{7,}\d", "[REDACTED_PHONE]", text)
    text = re.sub(r"\b\d{8}\b", "[REDACTED_ID]", text)
    text = re.sub(r"\b(Nom|Prenom)\s*:\s*[^\n]+", r"\1: [REDACTED_NAME]", text, flags=re.IGNORECASE)
    text = text.replace(child_pseudo_code, f"ENF-{child_pseudo_code}")
    return text


def run_deface(input_file: str, output_file: str, threshold: float = 0.15, scale: str | None = "1280x720") -> None:
    command = [
        "deface",
        input_file,
        "--output",
        output_file,
        "--replacewith",
        "blur",
        "--thresh",
        str(threshold),
        "--mask-scale",
        "1.3",
        "--backend",
        "auto",
    ]
    if scale:
        command.extend(["--scale", scale])
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    if completed.returncode != 0:
        stderr = completed.stderr.strip()[-500:]
        raise RuntimeError(f"deface failed: {stderr}")


def make_redacted_key(original_object_key: str) -> str:
    path = Path(original_object_key)
    return f"{path.parent.as_posix()}/redacted/{uuid.uuid4().hex}{path.suffix.lower()}"


def is_media_supported(mime_type: str) -> bool:
    return mime_type.startswith("image/") or mime_type.startswith("video/")


def redact_media_file(input_bytes: bytes, suffix: str) -> bytes:
    with tempfile.TemporaryDirectory() as tmp_dir:
        input_path = os.path.join(tmp_dir, f"input{suffix}")
        output_path = os.path.join(tmp_dir, f"output{suffix}")
        with open(input_path, "wb") as f:
            f.write(input_bytes)
        run_deface(input_path, output_path)
        with open(output_path, "rb") as f:
            return f.read()
