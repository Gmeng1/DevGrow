"""Build the free, instruction-only edition and its separate listing kit (Python 3.10+)."""
from __future__ import annotations

import argparse
import json
import shutil
import zipfile
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "platforms" / "agensi"
ZIP_NAME = "DevGrow-Agensi.zip"
MEDIA = ("logo.png", "01-import.png", "02-streaming.png", "03-handoffs.png")


def public_text(path: Path) -> str:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular source file: {path.name}")
    return path.read_text(encoding="utf-8").strip()


def validate_skill(text: str) -> None:
    # This project's two-field header uses a JSON-quoted string, a subset of YAML.
    lines = text.splitlines()
    if (len(lines) < 5 or lines[:2] != ["---", "name: devgrow"]
            or not lines[2].startswith("description: ") or lines[3] != "---"):
        raise ValueError("Expected devgrow name and quoted description in frontmatter")
    description = json.loads(lines[2].removeprefix("description: "))
    if not isinstance(description, str) or not description.strip() or not any(s.strip() for s in lines[4:]):
        raise ValueError("Missing description or instructions")
    if any(marker in text.lower() for marker in (
            "://", "](../", "](references/", "scripts/", "assets/", "~/.devgrow", "devgrow_home")):
        raise ValueError("The Agensi edition must work without local dependencies or external links")


def package(source: Path = SOURCE, license_file: Path = ROOT / "LICENSE") -> bytes:
    skill = public_text(source / "devgrow.md")
    validate_skill(skill)
    license_text = public_text(license_file)
    if not license_text.startswith("MIT License") or "Copyright" not in license_text:
        raise ValueError("Missing MIT notice")
    # Never walk the checkout. Give both entries fixed metadata for reproducible archives.
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, body in (("SKILL.md", skill), ("LICENSE", license_text)):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, (body + "\n").encode("utf-8"))
    if len(buf.getvalue()) > 50_000_000:
        raise ValueError("Archive exceeds the website upload limit")
    return buf.getvalue()


def listing(source: Path = SOURCE) -> dict:
    data = json.loads(public_text(source / "listing.json"))
    data["about"] = public_text(source / "about.md")
    prompt, separator, answer = public_text(source / "example.md").partition("\n---\n")
    if not (separator and prompt.strip() and answer.strip()):
        raise ValueError("Include both the sample request and its complete response")
    data.update(prompt=prompt.strip(), answer=answer.strip(), images=list(MEDIA[1:]))
    if data["price"] != "Free":
        raise ValueError("This build is for the free listing only")
    for key, limit in (("name", 60), ("summary", 300)):
        if not 1 <= len(data[key].strip()) <= limit:
            raise ValueError(f"Check the length of {key}")
    if not 3 <= len(data["actions"]) <= 6 or any(not s.strip() for s in data["actions"]):
        raise ValueError("Provide 3 to 6 concrete actions")
    if not data["about"] or not data["useCases"]:
        raise ValueError("Include a description and use cases")
    if not 1 <= len(data["categories"]) <= 3 or len(data["audience"]) > 4:
        raise ValueError("Check category or audience count")
    if len(data["cases"]) != len(MEDIA) - 1:
        raise ValueError("Expected one screenshot per example")
    rendered = json.dumps(data, ensure_ascii=False).lower()
    if any(term in rendered for term in ("://", "www.", "mailto:", "github.com")):
        raise ValueError("Remove outbound links from the public listing")
    return data


def page(source: Path = SOURCE) -> str:
    template = public_text(source / "page.html")
    if template.count("__LISTING_DATA__") != 1:
        raise ValueError("Expected one data slot in the listing page")
    payload = json.dumps(listing(source), ensure_ascii=False).replace("<", "\\u003c")
    return template.replace("__LISTING_DATA__", payload) + "\n"


def build(dest: Path) -> Path:
    blob, html = package(), page()
    for name in MEDIA:
        path = SOURCE / "media" / name
        limit = 5_000_000 if name == "logo.png" else 10_000_000
        if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= limit:
            raise ValueError(f"Check listing image: {name}")
    outputs = [dest, dest / "media", dest / "listing.html", dest / ZIP_NAME]
    outputs.extend(dest / "media" / name for name in MEDIA)
    if any(p.is_symlink() for p in outputs) or dest.resolve() == SOURCE.resolve():
        raise ValueError("Use a separate output directory without symlinked deliverables")
    (dest / "media").mkdir(parents=True, exist_ok=True)
    for name in MEDIA:
        shutil.copyfile(SOURCE / "media" / name, dest / "media" / name)
    (dest / "listing.html").write_text(html, encoding="utf-8")
    archive = dest / ZIP_NAME
    archive.write_bytes(blob)
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist" / "agensi")
    output = parser.parse_args().out_dir
    print("Upload ZIP:", build(output))
    print("Listing and media:", output / "listing.html")
