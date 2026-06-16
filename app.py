import json
import os
import sqlite3
from flask import Flask, jsonify, render_template, request

DB_PATH = "bookings.db"
BOOKING_JSON = "booking.json"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                branch TEXT NOT NULL,
                vehicle TEXT NOT NULL,
                pickup_time TEXT NOT NULL,
                days TEXT NOT NULL,
                service_tier TEXT NOT NULL,
                requests TEXT DEFAULT 'None'
            )
            """
        )


def migrate_json_to_sqlite(filename="booking.json"):
    if not os.path.exists(filename):
        return

    with get_db() as conn:
        count = conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
        if count > 0:
            return

        with open(filename, "r") as f:
            try:
                bookings = json.load(f)
            except json.JSONDecodeError:
                return

        for booking in bookings:
            conn.execute(
                """
                INSERT INTO bookings (name, branch, vehicle, pickup_time, days, service_tier, requests)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    booking.get("name", ""),
                    booking.get("branch", ""),
                    booking.get("vehicle", ""),
                    booking.get("pickup_time", ""),
                    booking.get("days", ""),
                    booking.get("service_tier", ""),
                    booking.get("requests", "None"),
                ),
            )


def load_bookings(filename=BOOKING_JSON):
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []


def save_bookings(bookings, filename=BOOKING_JSON):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(bookings, f, indent=4)


def booking_to_json_record(booking):
    return {
        "name": booking["name"] or "",
        "branch": booking["branch"] or "",
        "vehicle": booking["vehicle"] or "",
        "pickup_time": booking["pickup_time"] or "",
        "days": booking["days"] or "",
        "service_tier": booking["service_tier"] or "",
        "requests": booking["requests"] or "None",
    }


def add_booking(booking):
    record = booking_to_json_record(booking)

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO bookings (name, branch, vehicle, pickup_time, days, service_tier, requests)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["name"],
                record["branch"],
                record["vehicle"],
                record["pickup_time"],
                record["days"],
                record["service_tier"],
                record["requests"],
            ),
        )

    bookings = load_bookings()
    bookings.append(record)
    save_bookings(bookings)


init_db()
migrate_json_to_sqlite()

app = Flask(__name__)


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


@app.route("/")
def index():
    return render_template("carrental.html")


@app.route("/booking", methods=["GET", "POST", "OPTIONS"])
def order():
    if request.method == "OPTIONS":
        return "", 204

    if request.method == "POST":
        new_booking = {
            "name": request.form.get("ClientName", "").strip(),
            "branch": request.form.get("Branch", "").strip(),
            "vehicle": request.form.get("SelectedVehicle", "").strip(),
            "pickup_time": request.form.get("PickupTime", "").strip(),
            "days": request.form.get("Days", "").strip(),
            "service_tier": request.form.get("ServiceTier", "").strip(),
            "requests": request.form.get("Requests", "None").strip() or "None",
        }

        missing = [field for field, value in [
            ("Full Name", new_booking["name"]),
            ("Branch", new_booking["branch"]),
            ("Vehicle", new_booking["vehicle"]),
            ("Pickup Time", new_booking["pickup_time"]),
        ] if not value]

        if missing:
            return jsonify({
                "success": False,
                "message": f"Please fill in: {', '.join(missing)}",
            }), 400

        try:
            add_booking(new_booking)
        except (sqlite3.Error, OSError) as exc:
            return jsonify({
                "success": False,
                "message": f"Save error: {exc}",
            }), 500

        return jsonify({
            "success": True,
            "message": f"Booking confirmed for {new_booking['name']}! Saved to SQLite and booking.json.",
        })

    return render_template("carrental.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
