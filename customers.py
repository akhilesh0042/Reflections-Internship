"""customers.py - Customer CRUD operations."""

from db import run_query
from models import make_customer
from utils import RecordNotFoundError, log_activity


@log_activity
def add_customer(name, phone, email):
    """Add a customer and return customer_id."""
    row = run_query(
        "INSERT INTO customers (name, phone, email) VALUES (%s, %s, %s) RETURNING customer_id;",
        (name, phone, email),
        fetch="one",
    )
    return row[0]


def get_customers():
    """Return all customers."""
    return run_query(
        "SELECT customer_id, name, phone, email FROM customers ORDER BY customer_id;",
        fetch="all",
    )


def get_customer(customer_id):
    """Fetch a customer and return a Customer object."""
    row = run_query(
        "SELECT customer_id, name, phone, email FROM customers WHERE customer_id = %s;",
        (customer_id,),
        fetch="one",
    )
    if not row:
        raise RecordNotFoundError(f"Customer ID {customer_id} not found.")
    return make_customer(row)


@log_activity
def update_customer(customer_id, name, phone, email):
    """Update customer details."""
    count = run_query(
        "UPDATE customers SET name=%s, phone=%s, email=%s WHERE customer_id=%s;",
        (name, phone, email, customer_id),
    )
    if count == 0:
        raise RecordNotFoundError(f"Customer ID {customer_id} not found.")


@log_activity
def delete_customer(customer_id):
    """Delete a customer by ID."""
    count = run_query("DELETE FROM customers WHERE customer_id = %s;", (customer_id,))
    if count == 0:
        raise RecordNotFoundError(f"Customer ID {customer_id} not found.")
