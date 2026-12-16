"""models.py - Simple Customer model class."""


class Customer:
    """Represents a customer in the system."""

    def __init__(self, customer_id, name, phone, email):
        self.customer_id = customer_id
        self.name = name
        self.phone = phone
        self.email = email

    def get_discount_rate(self):
        """Return discount rate (0.0 by default)."""
        return 0.0

    def calculate_discount(self, subtotal):
        """Return rounded discount amount for a subtotal."""
        return round(float(subtotal) * self.get_discount_rate(), 2)


def make_customer(row):
    """Build a Customer object from a database row."""
    cid, name, phone, email = row
    return Customer(cid, name, phone, email)
