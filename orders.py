"""orders.py - Single-transaction order creation, viewing, and receipt billing."""

from db import get_connection, run_query
from models import make_customer
from utils import InsufficientStockError, RecordNotFoundError, log_activity


def _merge_items(items):
    """Sum quantities if the same product ID appears more than once."""
    merged = {}
    for pid, qty in items:
        if qty <= 0:
            raise ValueError("Quantity must be greater than 0.")
        merged[pid] = merged.get(pid, 0) + qty
    return list(merged.items())


@log_activity
def create_order(customer_id, items):
    """Place a multi-item order in one transaction (commit on success, rollback on error)."""
    if not items:
        raise ValueError("Order must have at least one item.")

    conn, cur = None, None
    try:
        conn = get_connection()
        cur = conn.cursor()

        # 1. Load customer
        cur.execute("SELECT customer_id, name, phone, email FROM customers WHERE customer_id = %s;", (customer_id,))
        cust_row = cur.fetchone()
        if not cust_row:
            raise RecordNotFoundError(f"Customer ID {customer_id} not found.")
        customer = make_customer(cust_row)

        # 2. Lock products, check stock, and compute subtotal
        cart = []
        subtotal = 0.0
        for pid, qty in _merge_items(items):
            cur.execute("SELECT name, price, quantity FROM products WHERE product_id = %s FOR UPDATE;", (pid,))
            prod = cur.fetchone()
            if not prod:
                raise RecordNotFoundError(f"Product ID {pid} not found.")
            pname, price, stock = prod
            if stock < qty:
                raise InsufficientStockError(f"Insufficient stock for '{pname}' (ID {pid}): need {qty}, have {stock}.")
            unit_price = float(price)
            line_total = round(unit_price * qty, 2)
            subtotal = round(subtotal + line_total, 2)
            cart.append((pid, pname, qty, unit_price, line_total))

        # 3. Calculate total and insert order + items + update stock
        discount = customer.calculate_discount(subtotal)
        total = round(subtotal - discount, 2)
        cur.execute(
            "INSERT INTO orders (customer_id, subtotal, discount, total) VALUES (%s, %s, %s, %s) RETURNING order_id, order_date;",
            (customer.customer_id, subtotal, discount, total),
        )
        order_id, order_date = cur.fetchone()

        for pid, _, qty, unit_price, _ in cart:
            cur.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s);",
                (order_id, pid, qty, unit_price),
            )
            cur.execute("UPDATE products SET quantity = quantity - %s WHERE product_id = %s;", (qty, pid))

        conn.commit()
        return {
            "order_id": order_id, "order_date": order_date,
            "customer_name": customer.name, "items": cart,
            "subtotal": subtotal, "discount": discount, "total": total,
        }
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


def get_orders():
    """Return all orders with customer name and total."""
    return run_query(
        """
        SELECT o.order_id, c.name, o.order_date, o.subtotal, o.discount, o.total
        FROM orders o INNER JOIN customers c ON o.customer_id = c.customer_id
        ORDER BY o.order_id DESC;
        """,
        fetch="all",
    )


def get_order_details(order_id):
    """Fetch one order and its line items for viewing/printing."""
    hdr = run_query(
        """
        SELECT o.order_id, o.order_date, c.customer_id, c.name, c.phone, c.email,
               o.subtotal, o.discount, o.total
        FROM orders o INNER JOIN customers c ON o.customer_id = c.customer_id
        WHERE o.order_id = %s;
        """,
        (order_id,),
        fetch="one",
    )
    if not hdr:
        raise RecordNotFoundError(f"Order ID {order_id} not found.")

    oid, odate, cid, cname, phone, email, sub, disc, tot = hdr
    customer = make_customer((cid, cname, phone, email))
    rows = run_query(
        """
        SELECT oi.product_id, p.name, oi.quantity, oi.unit_price
        FROM order_items oi INNER JOIN products p ON oi.product_id = p.product_id
        WHERE oi.order_id = %s ORDER BY oi.item_id;
        """,
        (order_id,),
        fetch="all",
    )
    items = [(pid, pname, qty, float(p), round(float(p) * qty, 2)) for pid, pname, qty, p in rows]
    return {
        "order_id": oid, "order_date": odate, "customer_name": customer.name,
        "items": items, "subtotal": float(sub), "discount": float(disc), "total": float(tot),
    }


def print_bill(order):
    """Print an aligned receipt for an order."""
    bar = "=" * 60
    print(f"\n{bar}\n{'ORDER RECEIPT':^60}\n{bar}")
    print(f"Order ID : #{order['order_id']}")
    print(f"Date     : {order['order_date'].strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Customer : {order['customer_name']}")
    print("-" * 60)
    print(f"{'Product':<26} {'Qty':>5} {'Price':>12} {'Total':>13}")
    print("-" * 60)
    for _, name, qty, price, line_total in order["items"]:
        print(f"{name[:25]:<26} {qty:>5} {price:>12.2f} {line_total:>13.2f}")
    print("-" * 60)
    print(f"{'TOTAL DUE:':<45} {order['total']:>13.2f}")
    print(bar)
