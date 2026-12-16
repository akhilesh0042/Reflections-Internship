"""file_handler.py - JSON product export and validated import."""

import json
import os

from db import get_connection, run_query
from utils import BASE_DIR, log_activity

DEFAULT_JSON = os.path.join(BASE_DIR, "data", "products.json")


def _valid_record(rec):
    """Validate one JSON product dict and return normalized tuple or None."""
    if not isinstance(rec, dict):
        return None
    name, cat = rec.get("name"), rec.get("category")
    price, qty = rec.get("price"), rec.get("quantity")
    reorder = rec.get("reorder_level", 10)
    sup_id = rec.get("supplier_id")

    if not (isinstance(name, str) and name.strip() and isinstance(cat, str) and cat.strip()):
        return None
    if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0:
        return None
    if isinstance(qty, bool) or not isinstance(qty, int) or qty < 0:
        return None
    if isinstance(reorder, bool) or not isinstance(reorder, int) or reorder < 0:
        return None
    if sup_id is not None and (isinstance(sup_id, bool) or not isinstance(sup_id, int) or sup_id <= 0):
        return None
    return (name.strip(), cat.strip(), round(float(price), 2), qty, reorder, sup_id)


@log_activity
def export_products_to_json(filepath=DEFAULT_JSON):
    """Save all products in PostgreSQL to a JSON file."""
    rows = run_query(
        "SELECT product_id, name, category, price, quantity, reorder_level, supplier_id FROM products ORDER BY product_id;",
        fetch="all",
    )
    items = [
        {"product_id": pid, "name": n, "category": c, "price": float(p),
         "quantity": q, "reorder_level": r, "supplier_id": sid}
        for pid, n, c, p, q, r, sid in rows
    ]
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)
    return filepath, len(items)


@log_activity
def import_products_from_json(filepath=DEFAULT_JSON):
    """Import products from JSON, skipping invalid records and duplicate names."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"Error: File not found: {filepath}")
        return {"imported": 0, "skipped": 0, "error": "FileNotFoundError"}
    except json.JSONDecodeError as err:
        print(f"Error: Invalid JSON in '{filepath}': {err}")
        return {"imported": 0, "skipped": 0, "error": "JSONDecodeError"}

    if not isinstance(data, list):
        print("Error: JSON file must contain a list of products.")
        return {"imported": 0, "skipped": 0, "error": "InvalidStructure"}

    conn, cur = None, None
    imported, skipped = 0, 0
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT LOWER(name) FROM products;")
        seen = {r[0] for r in cur.fetchall()}
        cur.execute("SELECT supplier_id FROM suppliers;")
        valid_suppliers = {r[0] for r in cur.fetchall()}

        for rec in data:
            parsed = _valid_record(rec)
            if not parsed or parsed[0].lower() in seen or (parsed[5] is not None and parsed[5] not in valid_suppliers):
                skipped += 1
                continue
            cur.execute(
                "INSERT INTO products (name, category, price, quantity, reorder_level, supplier_id) VALUES (%s,%s,%s,%s,%s,%s);",
                parsed,
            )
            seen.add(parsed[0].lower())
            imported += 1
        conn.commit()
        return {"imported": imported, "skipped": skipped, "error": None}
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()
