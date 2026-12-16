"""products.py - Product CRUD, search, sorting, and inventory stock functions."""

from db import get_connection, run_query
from utils import InsufficientStockError, RecordNotFoundError, log_activity

SORT_MAP = {"id": "p.product_id", "name": "p.name", "price": "p.price", "quantity": "p.quantity"}

BASE_SELECT = """
    SELECT p.product_id, p.name, p.category, p.price, p.quantity,
           p.reorder_level, COALESCE(s.name, 'None')
    FROM products p
    LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
"""


def _check_supplier_exists(supplier_id):
    if supplier_id is not None:
        if not run_query("SELECT 1 FROM suppliers WHERE supplier_id = %s;", (supplier_id,), fetch="one"):
            raise RecordNotFoundError(f"Supplier ID {supplier_id} not found.")


@log_activity
def add_product(name, category, price, quantity, reorder_level=10, supplier_id=None):
    """Add a new product and return its ID."""
    _check_supplier_exists(supplier_id)
    row = run_query(
        """
        INSERT INTO products (name, category, price, quantity, reorder_level, supplier_id)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING product_id;
        """,
        (name, category, price, quantity, reorder_level, supplier_id),
        fetch="one",
    )
    return row[0]


def get_products(sort_by="id", desc=False):
    """Return all products sorted by id, name, price, or quantity."""
    col = SORT_MAP.get(sort_by, "p.product_id")
    order = "DESC" if desc else "ASC"
    return run_query(f"{BASE_SELECT} ORDER BY {col} {order}, p.product_id ASC;", fetch="all")


def search_products(keyword):
    """Search products by name or category (case-insensitive ILIKE)."""
    pat = f"%{keyword}%"
    return run_query(
        f"{BASE_SELECT} WHERE p.name ILIKE %s OR p.category ILIKE %s ORDER BY p.product_id;",
        (pat, pat),
        fetch="all",
    )


def get_product(product_id):
    """Return a single product row or raise RecordNotFoundError."""
    row = run_query(f"{BASE_SELECT} WHERE p.product_id = %s;", (product_id,), fetch="one")
    if not row:
        raise RecordNotFoundError(f"Product ID {product_id} not found.")
    return row


@log_activity
def update_product(product_id, name, category, price, quantity, reorder_level, supplier_id):
    """Update an existing product."""
    _check_supplier_exists(supplier_id)
    count = run_query(
        """
        UPDATE products SET name=%s, category=%s, price=%s, quantity=%s, reorder_level=%s, supplier_id=%s
        WHERE product_id=%s;
        """,
        (name, category, price, quantity, reorder_level, supplier_id, product_id),
    )
    if count == 0:
        raise RecordNotFoundError(f"Product ID {product_id} not found.")


@log_activity
def delete_product(product_id):
    """Delete a product by ID."""
    count = run_query("DELETE FROM products WHERE product_id = %s;", (product_id,))
    if count == 0:
        raise RecordNotFoundError(f"Product ID {product_id} not found.")


@log_activity
def update_stock(product_id, delta):
    """Add or remove stock inside a transaction; reject negative resulting stock."""
    conn, cur = None, None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT name, quantity FROM products WHERE product_id = %s FOR UPDATE;", (product_id,))
        row = cur.fetchone()
        if not row:
            raise RecordNotFoundError(f"Product ID {product_id} not found.")
        name, old_qty = row
        new_qty = old_qty + delta
        if new_qty < 0:
            raise InsufficientStockError(f"Cannot remove {abs(delta)} from '{name}'. Only {old_qty} in stock.")
        cur.execute("UPDATE products SET quantity = %s WHERE product_id = %s;", (new_qty, product_id))
        conn.commit()
        return name, old_qty, new_qty
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


def check_availability(product_id):
    """Return stock availability details for a product."""
    pid, name, cat, price, qty, reorder, supplier = get_product(product_id)
    status = "Out of Stock" if qty == 0 else ("Low Stock" if qty <= reorder else "In Stock")
    return {"id": pid, "name": name, "category": cat, "price": float(price),
            "quantity": qty, "reorder_level": reorder, "supplier": supplier, "status": status}


def get_low_stock():
    """Return products where quantity <= reorder_level."""
    return run_query(
        """
        SELECT p.product_id, p.name, p.category, p.quantity, p.reorder_level, COALESCE(s.name, 'None')
        FROM products p LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
        WHERE p.quantity <= p.reorder_level
        ORDER BY p.quantity ASC, p.product_id ASC;
        """,
        fetch="all",
    )
