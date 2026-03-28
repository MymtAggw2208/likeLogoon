from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


DEFAULT_AUTHORS_DIR = Path(__file__).resolve().parent.parent / "data" / "authors"
DEFAULT_OUTPUT_CSV = Path(__file__).resolve().parent.parent / "works.generated.csv"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scan author text files and generate works CSV template."
    )
    parser.add_argument(
        "--authors-dir",
        default=str(DEFAULT_AUTHORS_DIR),
        help=f"Authors directory (default: {DEFAULT_AUTHORS_DIR})",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT_CSV),
        help=f"Output CSV path (default: {DEFAULT_OUTPUT_CSV})",
    )
    parser.add_argument(
        "--include-disabled",
        action="store_true",
        help="Include authors with enabled=false in manifest.",
    )
    return parser.parse_args()


def load_manifest(manifest_path: Path) -> dict:
    with manifest_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def infer_title_from_file(file_path: Path) -> str:
    return file_path.stem


def scan_authors(authors_dir: Path, include_disabled: bool) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    author_dirs = sorted([p for p in authors_dir.iterdir() if p.is_dir()])

    for author_dir in author_dirs:
        manifest_path = author_dir / "manifest.json"
        if not manifest_path.exists():
            continue

        manifest = load_manifest(manifest_path)
        author_id = str(manifest.get("author_id", "")).strip()
        if not author_id:
            continue

        enabled = bool(manifest.get("enabled", True))
        if not include_disabled and not enabled:
            continue

        texts_dir = author_dir / "texts"
        if not texts_dir.exists():
            continue

        text_files = sorted([p for p in texts_dir.iterdir() if p.is_file() and p.suffix.lower() == ".txt"])
        for text_file in text_files:
            relative_file = text_file.relative_to(author_dir).as_posix()
            rows.append(
                {
                    "author_id": author_id,
                    "file": relative_file,
                    "title": infer_title_from_file(text_file),
                    "year": "",
                    "source_type": "personal_copy",
                    "copyright_status": "check_required",
                }
            )

    return rows


def write_csv(output_path: Path, rows: list[dict[str, str]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["author_id", "file", "title", "year", "source_type", "copyright_status"]
    with output_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    args = parse_args()
    authors_dir = Path(args.authors_dir)
    if not authors_dir.exists():
        raise FileNotFoundError(f"Authors directory not found: {authors_dir}")

    rows = scan_authors(authors_dir, include_disabled=args.include_disabled)
    output_path = Path(args.output)
    write_csv(output_path, rows)
    print(f"Generated CSV: {output_path}")
    print(f"Rows: {len(rows)}")


if __name__ == "__main__":
    main()
