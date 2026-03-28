from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path


DEFAULT_AUTHORS_DIR = Path(__file__).resolve().parent.parent / "data" / "authors"


def slugify_author_id(name: str) -> str:
    normalized = name.strip().lower()
    normalized = re.sub(r"\s+", "_", normalized)
    normalized = re.sub(r"[^a-z0-9_\-]", "_", normalized)
    normalized = re.sub(r"_+", "_", normalized).strip("_")
    if not normalized:
        normalized = "author"
    return normalized


def build_manifest(author_id: str, display_name: str) -> dict:
    return {
        "author_id": author_id,
        "display_name": display_name,
        "aliases": [],
        "language": "ja",
        "enabled": True,
        "notes": "local data only",
        "works": [
            {
                "file": "texts/work_01.txt",
                "title": "作品1",
                "year": None,
                "source_type": "personal_copy",
                "copyright_status": "check_required",
            }
        ],
    }


def create_author_skeleton(authors_dir: Path, author_id: str, display_name: str, force: bool) -> tuple[str, Path]:
    author_dir = authors_dir / author_id
    texts_dir = author_dir / "texts"
    manifest_path = author_dir / "manifest.json"
    sample_text_path = texts_dir / "work_01.txt"

    if author_dir.exists() and not force:
        raise FileExistsError(
            f"Author directory already exists: {author_dir} (use --force to overwrite manifest only)"
        )

    texts_dir.mkdir(parents=True, exist_ok=True)

    manifest = build_manifest(author_id, display_name)
    with manifest_path.open("w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    if not sample_text_path.exists():
        sample_text_path.write_text(
            "ここに作品テキストをUTF-8で配置してください。\n"
            "500文字以上の入力文で分析してください。\n",
            encoding="utf-8",
        )
    return author_id, author_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create author folders and manifest.json templates for local style analyzer."
    )
    parser.add_argument(
        "--authors",
        nargs="+",
        help="Display names of authors. Example: --authors 夏目漱石 芥川龍之介",
    )
    parser.add_argument(
        "--csv",
        help=(
            "Path to CSV file with 'author_id,display_name' columns. "
            "When specified, CSV input is used instead of --authors."
        ),
    )
    parser.add_argument(
        "--authors-dir",
        default=str(DEFAULT_AUTHORS_DIR),
        help=f"Target authors directory (default: {DEFAULT_AUTHORS_DIR})",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite manifest.json if author directory already exists.",
    )
    return parser.parse_args()


def load_authors_from_csv(csv_path: Path) -> list[tuple[str, str]]:
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    rows: list[tuple[str, str]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("CSV header is missing.")

        required = {"author_id", "display_name"}
        missing = required - set(reader.fieldnames)
        if missing:
            raise ValueError(f"CSV missing required columns: {sorted(missing)}")

        for idx, row in enumerate(reader, start=2):
            author_id = (row.get("author_id") or "").strip()
            display_name = (row.get("display_name") or "").strip()
            if not author_id or not display_name:
                raise ValueError(f"Empty author_id/display_name at CSV line {idx}")
            if not re.match(r"^[a-z0-9_\-]+$", author_id):
                raise ValueError(
                    f"Invalid author_id '{author_id}' at CSV line {idx}. "
                    "Use only a-z, 0-9, '_' and '-'."
                )
            rows.append((author_id, display_name))

    seen: set[str] = set()
    for author_id, _ in rows:
        if author_id in seen:
            raise ValueError(f"Duplicate author_id in CSV: {author_id}")
        seen.add(author_id)
    return rows


def resolve_author_specs(args: argparse.Namespace) -> list[tuple[str, str]]:
    if args.csv:
        return load_authors_from_csv(Path(args.csv))
    if args.authors:
        return [(slugify_author_id(name), name) for name in args.authors]
    raise ValueError("Provide either --authors or --csv.")


def main() -> None:
    args = parse_args()
    authors_dir = Path(args.authors_dir)
    authors_dir.mkdir(parents=True, exist_ok=True)
    specs = resolve_author_specs(args)

    print(f"Target directory: {authors_dir}")
    created = 0
    for author_id, display_name in specs:
        try:
            _, author_dir = create_author_skeleton(
                authors_dir,
                author_id=author_id,
                display_name=display_name,
                force=args.force,
            )
            print(f"[OK] {display_name} -> {author_id} ({author_dir})")
            created += 1
        except Exception as exc:
            print(f"[SKIP] {display_name}: {exc}")

    print(f"Completed. Created/updated: {created} / {len(specs)}")


if __name__ == "__main__":
    main()
