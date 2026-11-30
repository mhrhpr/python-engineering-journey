"""Summarize sales amounts from a one-column CSV/text file.

The refactor keeps the original learning goal while adding a stable file path,
exact decimal arithmetic, input validation, type hints, and separate functions.
"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import sys
from typing import Sequence

DATA_FILE = Path(__file__).parent / "data" / "sales.csv"


def load_sales(path: Path) -> list[Decimal]:
    """Read one sales amount per line and reject invalid or negative values."""
    if not path.is_file():
        raise FileNotFoundError(f"Sales data file was not found: {path}")

    sales: list[Decimal] = []
    with path.open("r", encoding="utf-8-sig") as file:
        for line_number, raw_value in enumerate(file, start=1):
            value = raw_value.strip()
            if not value:
                continue  # Ignore blank lines instead of converting int("").

            try:
                amount = Decimal(value)
            except InvalidOperation as error:
                raise ValueError(
                    f"Invalid amount on line {line_number}: {value!r}"
                ) from error

            if not amount.is_finite() or amount < 0:
                raise ValueError(
                    f"Amount on line {line_number} must be finite and non-negative."
                )
            sales.append(amount)

    if not sales:
        raise ValueError("The sales file does not contain any valid amounts.")
    return sales


def summarize_sales(sales: Sequence[Decimal]) -> dict[str, Decimal | int]:
    """Calculate total, count, average, highest, and lowest sales amounts."""
    if not sales:
        raise ValueError("At least one sales amount is required.")

    total = sum(sales, start=Decimal("0"))
    count = len(sales)
    average = (total / count).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return {
        "total": total,
        "orders": count,
        "average": average,
        "highest": max(sales),
        "lowest": min(sales),
    }


def main() -> int:
    """Run the analyzer and return a process exit code."""
    try:
        summary = summarize_sales(load_sales(DATA_FILE))
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Total sales : {summary['total']:.2f}")
    print(f"Orders      : {summary['orders']}")
    print(f"Average     : {summary['average']:.2f}")
    print(f"Highest     : {summary['highest']:.2f}")
    print(f"Lowest      : {summary['lowest']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
