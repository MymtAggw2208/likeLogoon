from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


DEFAULT_AUTHORS_DIR = Path(__file__).resolve().parent.parent / "data" / "authors"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Update works entries in manifest.json files from CSV."
    )
    parser.add_argument(
        "--csv",
        required=True,
        help="CSV path. Required columns: author_id,file,title",
    )
    parser.add_argument(
        "--authors-dir",
        default=str(DEFAULT_AUTHORS_DIR),
        help=f"Authors directory (default: {DEFAULT_AUTHORS_DIR})",
    )
    parser.add_argument(
        "--mode",
        choices=["append", "replace"],
        default="append",
        help="append: add new works, replace: overwrite all works for each author in CSV",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without writing files.",
    )
    return parser.parse_args()


def load_rows(csv_path: Path) -> list[dict[str, str]]:
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("CSV header is missing.")

        required = {"author_id", "file", "title"}
        missing = required - set(reader.fieldnames)
        if missing:
            raise ValueError(f"CSV missing required columns: {sorted(missing)}")

        rows: list[dict[str, str]] = []
        for idx, row in enumerate(reader, start=2):
            author_id = (row.get("author_id") or "").strip()
            file_path = (row.get("file") or "").strip()
            title = (row.get("title") or "").strip()
            if not author_id or not file_path or not title:
                raise ValueError(f"Empty required values at line {idx}")

            rows.append(
                {
                    "author_id": author_id,
                    "file": file_path,
                    "title": title,
                    "year": (row.get("year") or "").strip(),
                    "source_type": (row.get("source_type") or "").strip(),
                    "copyright_status": (row.get("copyright_status") or "").strip(),
                }
            )
        return rows


def normalize_work(row: dict[str, str]) -> dict:
    year_val = None
    if row["year"]:
        try:
            year_val = int(row["year"])
        except ValueError as exc:
            raise ValueError(f"Invalid year for {row['author_id']} / {row['file']}: {row['year']}") from exc

    return {
        "file": row["file"],
        "title": row["title"],
        "year": year_val,
        "source_type": row["source_type"] or "personal_copy",
        "copyright_status": row["copyright_status"] or "check_required",
    }


def group_by_author(rows: list[dict[str, str]]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(row["author_id"], []).append(normalize_work(row))
    return grouped


def merge_works(existing: list[dict], incoming: list[dict]) -> list[dict]:
    by_file = {w["file"]: w for w in existing}
    for work in incoming:
        by_file[work["file"]] = work
    return list(by_file.values())


def update_manifests(
    authors_dir: Path,
    grouped_works: dict[str, list[dict]],
    mode: str,
    dry_run: bool,
) -> None:
    updated = 0
    skipped = 0

    for author_id, incoming_works in grouped_works.items():
        manifest_path = authors_dir / author_id / "manifest.json"
        if not manifest_path.exists():
            print(f"[SKIP] manifest not found: {manifest_path}")
            skipped += 1
            continue

        with manifest_path.open("r", encoding="utf-8") as f:
            manifest = json.load(f)

        existing_works = manifest.get("works", [])
        if mode == "replace":
            new_works = incoming_works
        else:
            new_works = merge_works(existing_works, incoming_works)

        manifest["works"] = new_works

        if dry_run:
            print(f"[DRY-RUN] {author_id}: {len(existing_works)} -> {len(new_works)} works")
        else:
            with manifest_path.open("w", encoding="utf-8") as f:
                json.dump(manifest, f, ensure_ascii=False, indent=2)
            print(f"[OK] {author_id}: {len(existing_works)} -> {len(new_works)} works")
            updated += 1

    total = len(grouped_works)
    if dry_run:
        print(f"Dry-run completed. Target authors: {total}, skipped: {skipped}")
    else:
        print(f"Completed. Updated: {updated}, skipped: {skipped}, target: {total}")


def main() -> None:
    args = parse_args()
    authors_dir = Path(args.authors_dir)
    rows = load_rows(Path(args.csv))
    grouped = group_by_author(rows)
    update_manifests(authors_dir, grouped, mode=args.mode, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
