"""Source extraction: read CSV files and enforce file-level contracts."""

import csv
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CsvRow:
    """A CSV record plus its original, 1-based file line number."""

    line_number: int
    values: dict[str, str]


def read_csv_rows(path: Path, required_columns: set[str]) -> list[CsvRow]:
    """Read a CSV file and fail fast when its header contract is broken.

    Row-level value problems are handled later by the transformation layer.
    A missing column or malformed row shape is a file-level contract failure.
    """
    if not path.is_file():
        raise FileNotFoundError(f"Input file does not exist: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(f"{path.name}: CSV header is missing.")

        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError(f"{path.name}: duplicate column names are not allowed.")

        missing = required_columns - set(reader.fieldnames)
        if missing:
            raise ValueError(
                f"{path.name}: missing required columns: {', '.join(sorted(missing))}"
            )

        rows: list[CsvRow] = []
        for line_number, raw_row in enumerate(reader, start=2):
            # DictReader stores extra unlabelled values under the None key.
            if None in raw_row:
                raise ValueError(
                    f"{path.name}:{line_number}: row contains more values than the header."
                )

            values = {
                key: (value or "").strip()
                for key, value in raw_row.items()
                if key is not None
            }

            # Empty physical lines do not represent business records.
            if not any(values.values()):
                continue

            rows.append(CsvRow(line_number=line_number, values=values))

    return rows
