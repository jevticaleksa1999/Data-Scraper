import csv
import json
from pathlib import Path

from .config import FIELDS


def csv_safe(value):
    """Protect spreadsheet users from formula interpretation of scraped cells."""
    text = str(value)
    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):
        return "'" + text
    return text


def export_records(records, mode, output_dir):
    if not records:
        raise ValueError("No records to export.")
    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)
    csv_path = folder / f"{mode}.csv"
    json_path = folder / f"{mode}.json"
    fields = FIELDS[mode]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows({field: csv_safe(row[field]) for field in fields} for row in records)
    with json_path.open("w", encoding="utf-8") as handle:
        json.dump(records, handle, ensure_ascii=False, indent=2)
    return csv_path, json_path
