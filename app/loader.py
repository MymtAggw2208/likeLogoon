from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class WorkEntry:
    file: str
    title: str
    year: int | None = None
    source_type: str | None = None
    copyright_status: str | None = None


@dataclass
class AuthorData:
    author_id: str
    display_name: str
    aliases: list[str]
    language: str
    enabled: bool
    notes: str
    works: list[WorkEntry]
    base_dir: Path


def _load_manifest(manifest_path: Path) -> dict[str, Any]:
    with manifest_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _validate_author(manifest: dict[str, Any], author_dir: Path) -> AuthorData:
    required_fields = {"author_id", "display_name", "language", "enabled", "works"}
    missing = required_fields - set(manifest.keys())
    if missing:
        raise ValueError(f"Missing fields in {author_dir}: {sorted(missing)}")

    author_id = manifest["author_id"]
    if author_id != author_dir.name:
        raise ValueError(f"author_id mismatch: {author_id} != {author_dir.name}")

    language = manifest["language"]
    if language != "ja":
        raise ValueError(f"Only Japanese is supported. Got: {language}")

    works_data = manifest.get("works", [])
    if not isinstance(works_data, list) or len(works_data) == 0:
        raise ValueError(f"No works found in {author_dir}")

    works: list[WorkEntry] = []
    for work in works_data:
        if "file" not in work or "title" not in work:
            raise ValueError(f"Each work requires 'file' and 'title' in {author_dir}")
        work_file = author_dir / work["file"]
        if not work_file.exists():
            raise ValueError(f"Missing text file: {work_file}")
        if work_file.stat().st_size == 0:
            raise ValueError(f"Empty text file: {work_file}")
        works.append(
            WorkEntry(
                file=work["file"],
                title=work["title"],
                year=work.get("year"),
                source_type=work.get("source_type"),
                copyright_status=work.get("copyright_status"),
            )
        )

    return AuthorData(
        author_id=author_id,
        display_name=manifest["display_name"],
        aliases=manifest.get("aliases", []),
        language=language,
        enabled=bool(manifest["enabled"]),
        notes=manifest.get("notes", ""),
        works=works,
        base_dir=author_dir,
    )


def load_authors(authors_root: Path) -> list[AuthorData]:
    if not authors_root.exists():
        raise ValueError(f"Authors directory not found: {authors_root}")

    author_dirs = [p for p in authors_root.iterdir() if p.is_dir()]
    author_ids_seen: set[str] = set()
    authors: list[AuthorData] = []

    for author_dir in sorted(author_dirs):
        manifest_path = author_dir / "manifest.json"
        if not manifest_path.exists():
            continue
        manifest = _load_manifest(manifest_path)
        author = _validate_author(manifest, author_dir)
        if author.author_id in author_ids_seen:
            raise ValueError(f"Duplicate author_id found: {author.author_id}")
        author_ids_seen.add(author.author_id)
        if author.enabled:
            authors.append(author)

    if not authors:
        raise ValueError("No enabled authors loaded. Check manifests.")
    return authors


def collect_author_texts(author: AuthorData) -> str:
    texts: list[str] = []
    for work in author.works:
        work_path = author.base_dir / work.file
        with work_path.open("r", encoding="utf-8") as f:
            texts.append(f.read().strip())
    return "\n".join(t for t in texts if t)
