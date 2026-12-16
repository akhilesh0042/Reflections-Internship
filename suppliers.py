"""suppliers.py - Supplier CRUD operations and supplier-product JOIN query."""

from db import run_query
from utils import RecordNotFoundError, log_activity


@log_activity
def add_supplier(name, phone, email, address):
    """Add a new supplier and return its ID."""
    row = run_query(
        "INSERT INTO suppliers (name, phone, email, address) VALUES (%s, %s, %s, %s) RETURNING supplier_id;",
        (name, phone, email, address),
        fetch="one",
    )
    return row[0]


def get_suppliers():
    """Return all suppliers."""
    return run_query("SELECT supplier_id, name, phone, email, address FROM suppliers ORDER BY supplier_id;", fetch="all")


def get_supplier(supplier_id):
    """Fetch one supplier or raise RecordNotFoundError."""
    row = run_query(
        "SELECT supplier_id, name, phone, email, address FROM suppliers WHERE supplier_id = %s;",
        (supplier_id,),
        fetch="one",
    )
    if not row:
        raise RecordNotFoundError(f"Supplier ID {supplier_id} not found.")
    return row


@log_activity
def update_supplier(supplier_id, name, phone, email, address):
    """Update supplier details."""
    count = run_query(
        "UPDATE suppliers SET name=%s, phone=%s, email=%s, address=%s WHERE supplier_id=%s;",
        (name, phone, email, address, supplier_id),
    )
    if count == 0:
        raise RecordNotFoundError(f"Supplier ID {supplier_id} not found.")


@log_activity
def delete_supplier(supplier_id):
    """Delete a supplier (linked products keep NULL supplier_id)."""
    count = run_query("DELETE FROM suppliers WHERE supplier_id = %s;", (supplier_id,))
    if count == 0:
        raise RecordNotFoundError(f"Supplier ID {supplier_id} not found.")


def get_supplier_products(supplier_id):
    """Return (supplier_row, products_list) using an INNER JOIN."""
    supplier = get_supplier(supplier_id)
    rows = run_query(
        """
        SELECT p.product_id, p.name, p.category, p.price, p.quantity, s.name
        FROM products p
        INNER JOIN suppliers s ON p.supplier_id = s.supplier_id
        WHERE s.supplier_id = %s
        ORDER BY p.product_id;
        """,
        (supplier_id,),
        fetch="all",
    )
    return supplier, rows
