"""reports.py - Timestamped CSV report generators for inventory and sales."""

import csv
import os
from datetime import datetime

from db import run_query
from utils import BASE_DIR, log_activity

REPORTS_DIR = os.path.join(BASE_DIR, "reports")


def _write_csv(prefix, headers, rows):
    """Write rows to a timestamped CSV file inside reports/."""
    os.makedirs(REPORTS_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(REPORTS_DIR, f"{prefix}_{stamp}.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    return path, len(rows)


@log_activity
def generate_inventory_report():
    """Export all products with stock and supplier name to CSV."""
    rows = run_query(
        """
        SELECT p.product_id, p.name, p.category, p.price, p.quantity,
               p.reorder_level, COALESCE(s.name, 'None')
        FROM products p LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
        ORDER BY p.product_id;
        """,
        fetch="all",
    )
    headers = ["Product ID", "Name", "Category", "Price", "Quantity", "Reorder Level", "Supplier"]
    return _write_csv("inventory_report", headers, rows)


@log_activity
def generate_sales_report():
    """Export all orders with customer and totals to CSV."""
    rows = run_query(
        """
        SELECT o.order_id, c.name, o.order_date, o.total
        FROM orders o INNER JOIN customers c ON o.customer_id = c.customer_id
        ORDER BY o.order_id;
        """,
        fetch="all",
    )
    formatted = [
        (oid, cname, odate.strftime("%Y-%m-%d %H:%M:%S"), f"{float(tot):.2f}")
        for oid, cname, odate, tot in rows
    ]
    headers = ["Order ID", "Customer", "Order Date", "Total"]
    return _write_csv("sales_report", headers, formatted)
