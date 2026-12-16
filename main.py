"""main.py - Interactive CLI menu for the Inventory and Order Management System."""

import psycopg2

import customers
import orders
import products
import reports
import suppliers
from db import init_db
from file_handler import DEFAULT_JSON, export_products_to_json, import_products_from_json
from utils import (
    InsufficientStockError,
    RecordNotFoundError,
    get_email,
    get_int,
    get_optional_int,
    get_phone,
    get_price,
    get_text,
    print_table,
)

PROD_COLS = ["ID", "Name", "Category", "Price", "Qty", "Reorder", "Supplier"]


def _fmt_products(rows):
    return [(pid, n, c, f"{float(p):.2f}", q, r, s) for pid, n, c, p, q, r, s in rows]


def products_menu():
    """Submenu for Product Management."""
    while True:
        print("\n--- Products ---\n1. Add  2. View All  3. Search  4. Update  5. Delete  6. Sort  0. Back")
        ch = input("Choice: ").strip()
        try:
            if ch == "1":
                pid = products.add_product(
                    get_text("Name: "), get_text("Category: "), get_price("Price: "),
                    get_int("Quantity: ", allow_zero=True), get_int("Reorder level: ", allow_zero=True),
                    get_optional_int("Supplier ID (Enter to skip): "),
                )
                print(f"Product added (ID {pid}).")
            elif ch == "2":
                print_table(PROD_COLS, _fmt_products(products.get_products()), "No products found.")
            elif ch == "3":
                kw = get_text("Search name/category: ")
                print_table(PROD_COLS, _fmt_products(products.search_products(kw)), f"No matches for '{kw}'.")
            elif ch == "4":
                pid = get_int("Product ID to update: ")
                cur = products.get_product(pid)
                print(f"Editing '{cur[1]}' (Price: {float(cur[3]):.2f}, Qty: {cur[4]})")
                products.update_product(
                    pid, get_text("New name: "), get_text("New category: "), get_price("New price: "),
                    get_int("New quantity: ", allow_zero=True), get_int("New reorder level: ", allow_zero=True),
                    get_optional_int("New supplier ID (Enter to skip): "),
                )
                print("Product updated.")
            elif ch == "5":
                products.delete_product(get_int("Product ID to delete: "))
                print("Product deleted.")
            elif ch == "6":
                f_map = {"1": "name", "2": "price", "3": "quantity"}
                field = f_map.get(input("Sort by (1.Name 2.Price 3.Qty): ").strip())
                if not field:
                    print("Invalid sort field.")
                    continue
                desc = input("Order (1.Asc 2.Desc): ").strip() == "2"
                print_table(PROD_COLS, _fmt_products(products.get_products(field, desc)), "No products found.")
            elif ch == "0":
                break
            else:
                print("Invalid option.")
        except (RecordNotFoundError, ValueError) as err:
            print(f"Error: {err}")
        except psycopg2.IntegrityError:
            print("Error: Cannot delete product linked to existing orders.")
        except psycopg2.Error as err:
            print(f"Database error: {err}")


def suppliers_menu():
    """Submenu for Supplier Management."""
    while True:
        print("\n--- Suppliers ---\n1. Add  2. View All  3. Update  4. Delete  5. Products by Supplier  0. Back")
        ch = input("Choice: ").strip()
        try:
            if ch == "1":
                sid = suppliers.add_supplier(get_text("Name: "), get_phone(), get_email(), get_text("Address: "))
                print(f"Supplier added (ID {sid}).")
            elif ch == "2":
                print_table(["ID", "Name", "Phone", "Email", "Address"], suppliers.get_suppliers(), "No suppliers found.")
            elif ch == "3":
                sid = get_int("Supplier ID to update: ")
                cur = suppliers.get_supplier(sid)
                print(f"Editing '{cur[1]}'")
                suppliers.update_supplier(sid, get_text("New name: "), get_phone(), get_email(), get_text("New address: "))
                print("Supplier updated.")
            elif ch == "4":
                suppliers.delete_supplier(get_int("Supplier ID to delete: "))
                print("Supplier deleted.")
            elif ch == "5":
                sup, rows = suppliers.get_supplier_products(get_int("Supplier ID: "))
                print(f"\nProducts supplied by {sup[1]}:")
                formatted = [(pid, n, c, f"{float(p):.2f}", q, s) for pid, n, c, p, q, s in rows]
                print_table(["ID", "Name", "Category", "Price", "Qty", "Supplier"], formatted, "No products for this supplier.")
            elif ch == "0":
                break
            else:
                print("Invalid option.")
        except (RecordNotFoundError, ValueError) as err:
            print(f"Error: {err}")
        except psycopg2.Error as err:
            print(f"Database error: {err}")


def customers_menu():
    """Submenu for Customer Management."""
    while True:
        print("\n--- Customers ---\n1. Add  2. View All  3. Update  4. Delete  0. Back")
        ch = input("Choice: ").strip()
        try:
            if ch == "1":
                cid = customers.add_customer(get_text("Name: "), get_phone(), get_email())
                print(f"Customer added (ID {cid}).")
            elif ch == "2":
                print_table(["ID", "Name", "Phone", "Email"], customers.get_customers(), "No customers found.")
            elif ch == "3":
                cid = get_int("Customer ID to update: ")
                cur = customers.get_customer(cid)
                print(f"Editing '{cur.name}'")
                customers.update_customer(cid, get_text("New name: "), get_phone(), get_email())
                print("Customer updated.")
            elif ch == "4":
                customers.delete_customer(get_int("Customer ID to delete: "))
                print("Customer deleted.")
            elif ch == "0":
                break
            else:
                print("Invalid option.")
        except (RecordNotFoundError, ValueError) as err:
            print(f"Error: {err}")
        except psycopg2.IntegrityError:
            print("Error: Cannot delete customer with existing orders.")
        except psycopg2.Error as err:
            print(f"Database error: {err}")


def inventory_menu():
    """Submenu for Inventory Stock Control."""
    while True:
        print("\n--- Inventory ---\n1. Add Stock  2. Remove Stock  3. Check Availability  4. Low-Stock List  0. Back")
        ch = input("Choice: ").strip()
        try:
            if ch in ("1", "2"):
                pid = get_int("Product ID: ")
                qty = get_int("Quantity: ")
                delta = qty if ch == "1" else -qty
                name, old_q, new_q = products.update_stock(pid, delta)
                print(f"Updated '{name}': {old_q} -> {new_q}")
            elif ch == "3":
                info = products.check_availability(get_int("Product ID: "))
                print(f"\n{info['name']} | Stock: {info['quantity']} (Reorder: {info['reorder_level']}) | Status: {info['status']}")
            elif ch == "4":
                print_table(["ID", "Name", "Category", "Qty", "Reorder", "Supplier"], products.get_low_stock(), "No low-stock items.")
            elif ch == "0":
                break
            else:
                print("Invalid option.")
        except (RecordNotFoundError, InsufficientStockError, ValueError) as err:
            print(f"Error: {err}")
        except psycopg2.Error as err:
            print(f"Database error: {err}")


def orders_menu():
    """Submenu for Orders and Billing."""
    while True:
        print("\n--- Orders ---\n1. Create Order  2. View All Orders  3. View Order & Bill  0. Back")
        ch = input("Choice: ").strip()
        try:
            if ch == "1":
                cid = get_int("Customer ID: ")
                cust = customers.get_customer(cid)
                print(f"Customer: {cust.name}")
                items = []
                while True:
                    items.append((get_int("Product ID: "), get_int("Quantity: ")))
                    if input("Add another product? (y/n): ").strip().lower() != "y":
                        break
                summary = orders.create_order(cid, items)
                print("Order placed successfully!")
                orders.print_bill(summary)
            elif ch == "2":
                rows = [
                    (oid, cname, dt.strftime("%Y-%m-%d %H:%M"), f"{float(tot):.2f}")
                    for oid, cname, dt, sub, disc, tot in orders.get_orders()
                ]
                print_table(["Order ID", "Customer", "Date", "Total"], rows, "No orders found.")
            elif ch == "3":
                orders.print_bill(orders.get_order_details(get_int("Order ID: ")))
            elif ch == "0":
                break
            else:
                print("Invalid option.")
        except (RecordNotFoundError, InsufficientStockError, ValueError) as err:
            print(f"Order Error: {err}")
        except psycopg2.Error as err:
            print(f"Database error: {err}")


def reports_menu():
    """Submenu for CSV Report Export."""
    while True:
        print("\n--- Reports (CSV) ---\n1. Inventory Report  2. Sales Report  0. Back")
        ch = input("Choice: ").strip()
        try:
            if ch == "1":
                path, cnt = reports.generate_inventory_report()
                print(f"Saved inventory report ({cnt} rows): {path}")
            elif ch == "2":
                path, cnt = reports.generate_sales_report()
                print(f"Saved sales report ({cnt} rows): {path}")
            elif ch == "0":
                break
            else:
                print("Invalid option.")
        except psycopg2.Error as err:
            print(f"Database error: {err}")


def json_menu():
    """Submenu for JSON Export/Import."""
    while True:
        print("\n--- JSON Import/Export ---\n1. Export Products  2. Import Products  0. Back")
        ch = input("Choice: ").strip()
        try:
            if ch == "1":
                path, cnt = export_products_to_json(DEFAULT_JSON)
                print(f"Exported {cnt} products to {path}")
            elif ch == "2":
                path = input(f"JSON path (Enter for '{DEFAULT_JSON}'): ").strip() or DEFAULT_JSON
                res = import_products_from_json(path)
                if res["error"] is None:
                    print(f"Imported: {res['imported']}, Skipped: {res['skipped']}")
            elif ch == "0":
                break
            else:
                print("Invalid option.")
        except psycopg2.Error as err:
            print(f"Database error: {err}")


def main():
    """Initialize DB tables and start the main CLI loop."""
    try:
        init_db()
    except psycopg2.Error as err:
        print(f"Database connection error: {err}")
        return

    menus = {
        "1": products_menu, "2": suppliers_menu, "3": customers_menu,
        "4": inventory_menu, "5": orders_menu, "6": reports_menu, "7": json_menu,
    }
    print("=== Inventory & Order Management System ===")
    while True:
        print("\n1.Products  2.Suppliers  3.Customers  4.Inventory  5.Orders  6.Reports  7.JSON  8.Exit")
        choice = input("Select (1-8): ").strip()
        if choice == "8":
            print("Goodbye!")
            break
        action = menus.get(choice)
        if action:
            action()
        else:
            print("Invalid choice. Enter 1-8.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nExited by user.")
