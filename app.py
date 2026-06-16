import json
import os
from flask import Flask, render_template, request

def save_bookings(bookings, filename="booking.json"):
    with open(filename, "w") as f:
        json.dump(bookings, f, indent=4)


def load_bookings(filename="booking.json"):
    if os.path.exists(filename):
        with open(filename, "r") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []


bookings = load_bookings()

app = Flask(__name__)

# Serve your main HTML page
@app.route("/")
def index():
    return render_template("carrental.html")

# Route to handle the form submission
@app.route("/booking", methods=["GET", "POST"])
def order():
    if request.method == "POST":
        new_booking = {
            "name": request.form.get("ClientName"),
            "branch": request.form.get("Branch"),
            "vehicle": request.form.get("SelectedVehicle"),
            "pickup_time": request.form.get("PickupTime"),
            "days": request.form.get("Days"),
            "service_tier": request.form.get("ServiceTier"),
            "requests": request.form.get("Requests", "None")
        }

        bookings.append(new_booking)
        save_bookings(bookings)


        return f"Booking Success for {new_booking['name']}! Data saved to booking.json."

    return render_template("carrental.html")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
