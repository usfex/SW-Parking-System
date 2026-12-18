"""Validation and normalisation of values typed by users."""

import re
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation

from .errors import ValidationError

_EMAIL = re.compile(r"[^@\s]+@[^@\s.]+(\.[^@\s.]+)+")
_UNIVERSITY_ID = re.compile(r"[A-Z0-9]{4,12}")
MAX_FINE = Decimal("100000")
MIN_PASSWORD_LENGTH = 8


def require_text(value: str, label: str, max_length: int = 120) -> str:
    text = " ".join((value or "").split())
    if not text:
        raise ValidationError(f"Enter the {label}.")
    if len(text) > max_length:
        raise ValidationError(f"The {label} must be {max_length} characters or fewer.")
    return text


def normalise_plate(value: str) -> str:
    """Return one canonical spelling, so 'abc-123' and 'ABC 123' are the same car.

    Arabic letters are accepted, and Arabic-Indic digits become 0-9.
    """
    text = unicodedata.normalize("NFKC", value or "").upper()
    text = re.sub(r"[\s\-_.]+", "", text)
    if not text:
        raise ValidationError("Enter the plate number.")
    text = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in text)
    if not (3 <= len(text) <= 10 and text.isalnum() and any(c.isdigit() for c in text)):
        raise ValidationError(
            "Enter a valid plate number: 3 to 10 letters and digits, with at least one digit."
        )
    return text


def normalise_email(value: str) -> str:
    email = require_text(value, "email address").lower()
    if not _EMAIL.fullmatch(email):
        raise ValidationError("Enter a valid email address, such as name@university.edu.")
    return email


def normalise_university_id(value: str) -> str:
    university_id = require_text(value, "university ID").upper()
    if not _UNIVERSITY_ID.fullmatch(university_id):
        raise ValidationError("The university ID must be 4 to 12 letters or digits.")
    return university_id


def validate_password(value: str) -> str:
    if not value:
        raise ValidationError("Enter a password.")
    if (
        len(value) < MIN_PASSWORD_LENGTH
        or not any(c.isalpha() for c in value)
        or not any(c.isdigit() for c in value)
    ):
        raise ValidationError(
            f"The password needs at least {MIN_PASSWORD_LENGTH} characters, "
            "with a letter and a digit."
        )
    return value


def parse_date(value: "str | date", label: str) -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(require_text(value, label))
    except ValueError:
        raise ValidationError(f"Enter the {label} as YYYY-MM-DD.") from None


def parse_amount(value: "str | Decimal | int") -> Decimal:
    try:
        amount = Decimal(str(value).strip())
    except InvalidOperation:
        raise ValidationError("Enter the fine as a number, such as 150.") from None
    if not amount.is_finite() or not 0 < amount <= MAX_FINE:
        raise ValidationError(f"The fine must be more than 0 and at most {MAX_FINE:,} EGP.")
    if amount != round(amount, 2):
        raise ValidationError("The fine can have at most two decimal places.")
    return amount.quantize(Decimal("0.01"))


def parse_capacity(value: "str | int") -> int:
    try:
        capacity = int(str(value).strip())
    except ValueError:
        raise ValidationError("Enter the capacity as a whole number.") from None
    if not 1 <= capacity <= 500:
        raise ValidationError("The capacity must be between 1 and 500 spaces.")
    return capacity
