from __future__ import annotations

import os
import sqlite3
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)


BASE_DIR = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("DATABASE_PATH", str(BASE_DIR / "storefront.db")))
MANAGER_PASSWORD = os.environ.get("MANAGER_PASSWORD", "stock_master_2026")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exception: Exception | None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = sqlite3.connect(DATABASE)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL CHECK(price >= 0),
            stock_status TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            customer_email TEXT NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            order_status TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(product_id) REFERENCES products(id)
        );
        """
    )

    count = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        db.executemany(
            """
            INSERT INTO products (name, category, price, stock_status)
            VALUES (?, ?, ?, ?)
            """,
            [
                ("Wireless Noise-Canceling Headphones", "Electronics", 199.99, "In Stock"),
                ("Minimalist Leather Tote", "Fashion", 89.50, "Low Stock"),
                ("Ambient Table Lamp", "Home & Living", 64.00, "In Stock"),
                ("Hydrating Skin Serum", "Beauty", 38.75, "In Stock"),
                ("Performance Yoga Mat", "Sports", 52.25, "Out of Stock"),
            ],
        )
    db.commit()
    db.close()


def manager_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if not session.get("manager_logged_in"):
            flash("Manager login required.", "warning")
            return redirect(url_for("manager_login"))
        return view(**kwargs)

    return wrapped_view


def fetch_products() -> list[sqlite3.Row]:
    db = get_db()
    return db.execute(
        "SELECT id, name, category, price, stock_status FROM products ORDER BY id DESC"
    ).fetchall()


@app.route("/")
def storefront():
    return render_template("storefront.html", products=fetch_products())


@app.post("/order")
def place_order():
    customer_name = request.form.get("customer_name", "").strip()
    customer_email = request.form.get("customer_email", "").strip()
    product_id = request.form.get("product_id", "").strip()
    quantity = request.form.get("quantity", "").strip()

    if not all([customer_name, customer_email, product_id, quantity]):
        flash("Please complete every order field.", "danger")
        return redirect(url_for("storefront"))

    db = get_db()
    product = db.execute(
        "SELECT id, stock_status FROM products WHERE id = ?", (product_id,)
    ).fetchone()

    if product is None:
        flash("Selected product was not found.", "danger")
        return redirect(url_for("storefront"))

    if product["stock_status"] in {"Out of Stock", "Discontinued"}:
        flash("That product is currently unavailable.", "warning")
        return redirect(url_for("storefront"))

    try:
        qty_value = int(quantity)
        if qty_value < 1:
            raise ValueError
    except ValueError:
        flash("Quantity must be a positive number.", "danger")
        return redirect(url_for("storefront"))

    db.execute(
        """
        INSERT INTO orders (customer_name, customer_email, product_id, quantity, order_status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (customer_name, customer_email, product_id, qty_value, "Pending"),
    )
    db.commit()
    flash("Order received. Our team is preparing your cart.", "success")
    return redirect(url_for("storefront"))


@app.route("/manager_login", methods=["GET", "POST"])
def manager_login():
    if request.method == "POST":
        password = request.form.get("password", "")
        if password == MANAGER_PASSWORD:
            session["manager_logged_in"] = True
            flash("Manager access granted.", "success")
            return redirect(url_for("manager_panel"))
        flash("Incorrect password.", "danger")

    return render_template("manager_login.html")


@app.post("/manager_logout")
def manager_logout():
    session.clear()
    flash("Signed out of manager mode.", "info")
    return redirect(url_for("storefront"))


@app.route("/manager_panel")
@manager_required
def manager_panel():
    db = get_db()
    products = db.execute(
        "SELECT id, name, category, price, stock_status FROM products ORDER BY id DESC"
    ).fetchall()
    orders = db.execute(
        """
        SELECT orders.id, orders.customer_name, orders.customer_email, orders.quantity,
               orders.order_status, orders.created_at, products.name AS product_name
        FROM orders
        LEFT JOIN products ON products.id = orders.product_id
        ORDER BY orders.id DESC
        """
    ).fetchall()
    return render_template("manager_panel.html", products=products, orders=orders)


@app.post("/manager/products")
@manager_required
def create_product():
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    stock_status = request.form.get("stock_status", "").strip()
    price = request.form.get("price", "").strip()

    if not all([name, category, stock_status, price]):
        flash("All product fields are required.", "danger")
        return redirect(url_for("manager_panel"))

    try:
        price_value = float(price)
        if price_value < 0:
            raise ValueError
    except ValueError:
        flash("Price must be a valid positive number.", "danger")
        return redirect(url_for("manager_panel"))

    db = get_db()
    db.execute(
        """
        INSERT INTO products (name, category, price, stock_status)
        VALUES (?, ?, ?, ?)
        """,
        (name, category, price_value, stock_status),
    )
    db.commit()
    flash("Product created.", "success")
    return redirect(url_for("manager_panel"))


@app.post("/manager/products/<int:product_id>/edit")
@manager_required
def edit_product(product_id: int):
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    stock_status = request.form.get("stock_status", "").strip()
    price = request.form.get("price", "").strip()

    try:
        price_value = float(price)
        if price_value < 0:
            raise ValueError
    except ValueError:
        flash("Price must be a valid positive number.", "danger")
        return redirect(url_for("manager_panel"))

    db = get_db()
    db.execute(
        """
        UPDATE products
        SET name = ?, category = ?, price = ?, stock_status = ?
        WHERE id = ?
        """,
        (name, category, price_value, stock_status, product_id),
    )
    db.commit()
    flash("Product updated.", "success")
    return redirect(url_for("manager_panel"))


@app.post("/manager/products/<int:product_id>/delete")
@manager_required
def delete_product(product_id: int):
    db = get_db()
    db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()
    flash("Product removed.", "info")
    return redirect(url_for("manager_panel"))


@app.post("/manager/orders/<int:order_id>/status")
@manager_required
def update_order_status(order_id: int):
    status = request.form.get("order_status", "").strip()
    db = get_db()
    db.execute("UPDATE orders SET order_status = ? WHERE id = ?", (status, order_id))
    db.commit()
    flash("Order status updated.", "success")
    return redirect(url_for("manager_panel"))


@app.context_processor
def inject_choices():
    return {
        "categories": [
            "Electronics",
            "Fashion",
            "Home & Living",
            "Beauty",
            "Sports",
        ],
        "stock_statuses": [
            "In Stock",
            "Low Stock",
            "Out of Stock",
            "Discontinued",
        ],
        "order_statuses": [
            "Pending",
            "Confirmed",
            "Shipped",
            "Delivered",
            "Cancelled",
        ],
    }

init_db()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "80")), debug=True)
