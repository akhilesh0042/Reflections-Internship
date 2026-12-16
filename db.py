"""db.py - PostgreSQL connection config, table setup, and query helper."""

import psycopg2

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "inventory_db",
    "user": "postgres",
    "password": "aalthara",
}


def get_connection():
    """Return a new PostgreSQL database connection."""
    return psycopg2.connect(**DB_CONFIG)


def run_query(sql, params=(), fetch=None):
    """Run a parameterized SQL query safely with commit, rollback, and cleanup."""
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(sql, params)
        if fetch == "one":
            result = cur.fetchone()
        elif fetch == "all":
            result = cur.fetchall()
        else:
            result = cur.rowcount
        conn.commit()
        return result
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


def init_db():
    """Create all database tables if they do not exist."""
    tables = [
        """CREATE TABLE IF NOT EXISTS suppliers (
            supplier_id SERIAL PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            phone VARCHAR(20) NOT NULL,
            email VARCHAR(100) NOT NULL,
            address TEXT NOT NULL
        );""",
        """CREATE TABLE IF NOT EXISTS products (
            product_id SERIAL PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            category VARCHAR(100) NOT NULL,
            price NUMERIC(10, 2) NOT NULL CHECK (price > 0),
            quantity INT NOT NULL DEFAULT 0 CHECK (quantity >= 0),
            reorder_level INT NOT NULL DEFAULT 10 CHECK (reorder_level >= 0),
            supplier_id INT REFERENCES suppliers(supplier_id) ON DELETE SET NULL
        );""",
        """CREATE TABLE IF NOT EXISTS customers (
            customer_id SERIAL PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            phone VARCHAR(20) NOT NULL,
            email VARCHAR(100) NOT NULL
        );""",
        """CREATE TABLE IF NOT EXISTS orders (
            order_id SERIAL PRIMARY KEY,
            customer_id INT NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
            order_date TIMESTAMP NOT NULL DEFAULT NOW(),
            subtotal NUMERIC(10, 2) NOT NULL,
            discount NUMERIC(10, 2) NOT NULL,
            total NUMERIC(10, 2) NOT NULL
        );""",
        """CREATE TABLE IF NOT EXISTS order_items (
            item_id SERIAL PRIMARY KEY,
            order_id INT NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
            product_id INT NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
            quantity INT NOT NULL CHECK (quantity > 0),
            unit_price NUMERIC(10, 2) NOT NULL
        );""",
    ]
    for sql in tables:
        run_query(sql)
