"""utils.py - @log_activity decorator, custom exceptions, input validators, and table printer."""

import functools
import logging
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "activity.log")

logger = logging.getLogger("inventory_log")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)


class InsufficientStockError(Exception):
    """Raised when stock is too low for an order or stock removal."""


class RecordNotFoundError(Exception):
    """Raised when a requested record ID does not exist."""


def log_activity(func):
    """Log function name, timestamp, and SUCCESS/FAILED to activity.log."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            res = func(*args, **kwargs)
            logger.info(f"[{now}] {func.__name__} - SUCCESS")
            return res
        except Exception as err:
            logger.info(f"[{now}] {func.__name__} - FAILED ({type(err).__name__}: {err})")
            raise

    return wrapper


def get_text(prompt):
    """Prompt until a non-empty string is entered."""
    while True:
        val = input(prompt).strip()
        if val:
            return val
        print("Error: Cannot be empty.")


def get_int(prompt, allow_zero=False):
    """Prompt until a valid positive (or >= 0) integer is entered."""
    while True:
        try:
            val = int(input(prompt).strip())
            if val > 0 or (allow_zero and val == 0):
                return val
            print(f"Error: Enter a number {'>= 0' if allow_zero else '> 0'}.")
        except ValueError:
            print("Error: Enter a valid whole number.")


def get_price(prompt):
    """Prompt until a positive price is entered."""
    while True:
        try:
            val = round(float(input(prompt).strip()), 2)
            if val > 0:
                return val
            print("Error: Price must be greater than 0.")
        except ValueError:
            print("Error: Enter a valid price (e.g. 24.99).")


def get_phone(prompt="Phone (10 digits): "):
    """Prompt until a 10-digit phone number is entered."""
    while True:
        val = input(prompt).strip()
        if val.isdigit() and len(val) == 10:
            return val
        print("Error: Phone must be 10 digits.")


def get_email(prompt="Email: "):
    """Prompt until a valid email format is entered."""
    while True:
        val = input(prompt).strip()
        if " " not in val and val.count("@") == 1:
            local, domain = val.split("@")
            if local and "." in domain and not domain.startswith(".") and not domain.endswith("."):
                return val
        print("Error: Enter a valid email (e.g. user@example.com).")


def get_optional_int(prompt):
    """Prompt for a positive integer or blank (returns None)."""
    while True:
        raw = input(prompt).strip()
        if not raw:
            return None
        try:
            val = int(raw)
            if val > 0:
                return val
            print("Error: Enter a positive ID or press Enter to skip.")
        except ValueError:
            print("Error: Invalid number.")


def print_table(headers, rows, empty_msg="No records found."):
    """Print rows as an aligned ASCII table using f-strings."""
    if not rows:
        print(f"\n{empty_msg}")
        return
    str_rows = [[str(c) if c is not None else "-" for c in r] for r in rows]
    widths = [max([len(h)] + [len(r[i]) for r in str_rows]) for i, h in enumerate(headers)]
    line = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    print(f"\n{line}")
    print("| " + " | ".join(f"{h:<{widths[i]}}" for i, h in enumerate(headers)) + " |")
    print(line)
    for r in str_rows:
        print("| " + " | ".join(f"{c:<{widths[i]}}" for i, c in enumerate(r)) + " |")
    print(line)
