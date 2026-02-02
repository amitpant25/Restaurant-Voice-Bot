

print("APP FILE LOADED")

from flask import Flask, jsonify, request
import sqlite3

app = Flask(__name__)
pending_orders = []

# ---------- DATABASE ----------
def init_db():
    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT,
            quantity INTEGER,
            status TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ---------- NLP HELPERS ----------
def detect_intent(text):
    text = text.lower()

    if "status" in text or "where" in text or "track" in text:
        return "status"
    if "cancel" in text or "remove" in text:
        return "cancel"
    if "change" in text or "modify" in text or "replace" in text:
        return "modify"

    return "order"


def nlp_process(text):
    text = text.lower()

    items_list = ["pizza", "burger", "coke", "pasta"]
    number_map = {
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5
    }

    words = text.split()
    orders = []
    current_qty = 1

    for word in words:
        if word.isdigit():
            current_qty = int(word)
            continue

        if word in number_map:
            current_qty = number_map[word]
            continue

        clean_word = word.rstrip("s")
        if clean_word in items_list:
            orders.append({
                "item": clean_word,
                "quantity": current_qty
            })
            current_qty = 1

    return orders


def get_last_order():
    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 1")
    order = cursor.fetchone()
    conn.close()
    return order

# ---------- ROUTES ----------
from flask import render_template

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/nlp-order", methods=["POST"])
def nlp_order():
    global pending_orders

    data = request.json
    text = data.get("text", "").lower()

    # 👉 CONFIRM ORDER
    if "confirm" in text or "yes" in text:
        if not pending_orders:
            return jsonify({
                "message": "You have no pending order to confirm."
            })

        conn = sqlite3.connect("orders.db")
        cursor = conn.cursor()

        for order in pending_orders:
            cursor.execute(
                "INSERT INTO orders (item, quantity, status) VALUES (?, ?, ?)",
                (order["item"], order["quantity"], "Preparing")
            )

        conn.commit()
        conn.close()
        pending_orders.clear()

        return jsonify({
            "message": "✅ Order confirmed! Enjoy music and beautiful ambience while your hot order is getting ready 🎶🍽️"
        })

    # 👉 STATUS
    if detect_intent(text) == "status":
        last = get_last_order()
        if not last:
            return jsonify({"message": "No orders found"})
        return jsonify({"message": f"Your last order is {last[3]}"})

    # 👉 NORMAL ORDER (HOLD, NOT SAVE)
    orders = nlp_process(text)

    if orders:
        pending_orders.extend(orders)

        summary = ", ".join(
            [f"{o['quantity']} {o['item']}" for o in orders]
        )

        return jsonify({
            "message": f"You ordered {summary}. Would you like to confirm your order?"
        })

    return jsonify({
        "message": "Sorry, I could not understand your order."
    })


# ---------- START SERVER ----------
print("STARTING FLASK SERVER")
app.run(debug=True)
