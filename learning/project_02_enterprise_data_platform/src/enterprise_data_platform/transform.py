"""Transform raw CSV rows into validated, typed business records."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation

from enterprise_data_platform.extract import CsvRow


@dataclass(frozen=True)
class Customer:
    customer_id: str
    customer_name: str
    segment: str
    region: str
    source_updated_at: str


@dataclass(frozen=True)
class Order:
    order_id: str
    customer_id: str
    order_date: str
    status: str
    amount_cents: int
    currency: str
    source_updated_at: str
    source_row_number: int


@dataclass(frozen=True)
class DataQualityIssue:
    source_name: str
    source_row_number: int
    record_id: str | None
    field_name: str
    issue_code: str
    message: str


def _required(values: dict[str, str], field: str) -> str:
    """Return a required, non-empty value or raise a clear validation error."""
    value = values.get(field, "").strip()
    if not value:
        raise ValueError(f"{field} is required")
    return value


def _utc_timestamp(value: str) -> str:
    """Parse an ISO-8601 timestamp and normalize it to UTC for safe comparison."""
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("updated_at must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat(timespec="microseconds").replace(
        "+00:00", "Z"
    )


def validate_customers(
    rows: list[CsvRow],
) -> tuple[list[Customer], list[DataQualityIssue]]:
    """Validate customer records; reject invalid rows and later duplicate keys."""
    accepted: list[Customer] = []
    issues: list[DataQualityIssue] = []
    seen_ids: set[str] = set()

    for row in rows:
        record_id = row.values.get("customer_id", "")
        try:
            customer_id = _required(row.values, "customer_id")
            if customer_id in seen_ids:
                raise ValueError("duplicate customer_id in this extract")
            customer = Customer(
                customer_id=customer_id,
                customer_name=_required(row.values, "customer_name"),
                segment=_required(row.values, "segment"),
                region=_required(row.values, "region"),
                source_updated_at=_utc_timestamp(_required(row.values, "updated_at")),
            )
            seen_ids.add(customer_id)
            accepted.append(customer)
        except (ValueError, KeyError) as error:
            issues.append(
                DataQualityIssue(
                    source_name="customers.csv",
                    source_row_number=row.line_number,
                    record_id=record_id or None,
                    field_name="record",
                    issue_code="invalid_customer",
                    message=str(error),
                )
            )

    return accepted, issues


def validate_orders(
    rows: list[CsvRow],
) -> tuple[list[Order], list[DataQualityIssue]]:
    """Validate order records and convert EUR to exact integer cents."""
    accepted: list[Order] = []
    issues: list[DataQualityIssue] = []
    seen_ids: set[str] = set()
    allowed_statuses = {"pending", "completed", "cancelled", "returned"}

    for row in rows:
        record_id = row.values.get("order_id", "")
        try:
            order_id = _required(row.values, "order_id")
            if order_id in seen_ids:
                raise ValueError("duplicate order_id in this extract")

            customer_id = _required(row.values, "customer_id")
            order_date = date.fromisoformat(_required(row.values, "order_date")).isoformat()

            status = _required(row.values, "status").lower()
            if status not in allowed_statuses:
                raise ValueError(f"unsupported order status: {status}")

            amount_text = _required(row.values, "amount")
            try:
                amount = Decimal(amount_text)
            except InvalidOperation as error:
                raise ValueError("amount must be a decimal number") from error

            if not amount.is_finite() or amount < 0:
                raise ValueError("amount must be finite and non-negative")

            rounded_amount = amount.quantize(Decimal("0.01"))
            if rounded_amount != amount:
                raise ValueError("EUR amount must have no more than two decimal places")

            currency = _required(row.values, "currency").upper()
            if currency != "EUR":
                raise ValueError("Phase 1 supports EUR only")

            order = Order(
                order_id=order_id,
                customer_id=customer_id,
                order_date=order_date,
                status=status,
                amount_cents=int(rounded_amount * 100),
                currency=currency,
                source_updated_at=_utc_timestamp(_required(row.values, "updated_at")),
                source_row_number=row.line_number,
            )
            seen_ids.add(order_id)
            accepted.append(order)
        except (ValueError, KeyError, InvalidOperation) as error:
            issues.append(
                DataQualityIssue(
                    source_name="orders.csv",
                    source_row_number=row.line_number,
                    record_id=record_id or None,
                    field_name="record",
                    issue_code="invalid_order",
                    message=str(error),
                )
            )

    return accepted, issues
