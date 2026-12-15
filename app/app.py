"""
CineBook - small order-tracking web app on top of cinebook.db

    pip install flask
    python app/app.py           ->  open http://127.0.0.1:5000

Pages
  /                 pick city + date, see movies and show times
  /show/<id>        seat map; pick seats and book (runs as ONE transaction)
  /my-bookings      look up bookings by email, cancel a booking
  /reports          live analysis queries from sql/queries.sql
"""
import os
import re
import sqlite3
import sys
from datetime import datetime

from flask import Flask, g, redirect, render_template, request, url_for, flash

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "cinebook.db")
app = Flask(__name__)
app.secret_key = "cinebook-demo"          # only for flash messages in the demo


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    con = g.pop("db", None)
    if con:
        con.close()


# ------------------------------------------------------------------ browse
@app.route("/")
def home():
    cities = db().execute("SELECT city_id, name FROM city ORDER BY name").fetchall()
    city = int(request.args.get("city", 1))
    day = request.args.get("date", "2026-11-28")
    rows = db().execute("""
        SELECT m.movie_id, m.title, m.language, m.certificate, m.duration_min,
               t.name AS theatre, sh.show_id, sc.screen_type,
               strftime('%H:%M', sh.show_start) AS at, sh.base_price,
               (SELECT COUNT(*) FROM seat s WHERE s.screen_id = sh.screen_id)
             - (SELECT COUNT(*) FROM booking_seat bs WHERE bs.show_id = sh.show_id) AS free
        FROM show sh
        JOIN movie m    ON m.movie_id    = sh.movie_id
        JOIN screen sc  ON sc.screen_id  = sh.screen_id
        JOIN theatre t  ON t.theatre_id  = sc.theatre_id
        WHERE t.city_id = ? AND date(sh.show_start) = ?
        ORDER BY m.title, t.name, sh.show_start""", (city, day)).fetchall()
    movies = {}
    for r in rows:
        movies.setdefault((r["title"], r["language"], r["certificate"], r["duration_min"]), []).append(r)
    return render_template("home.html", cities=cities, city=city, day=day, movies=movies)


@app.route("/show/<int:show_id>")
def show(show_id):
    info = db().execute("""
        SELECT sh.*, m.title, m.language, t.name AS theatre, sc.screen_no, sc.screen_type
        FROM show sh JOIN movie m USING (movie_id)
        JOIN screen sc USING (screen_id) JOIN theatre t USING (theatre_id)
        WHERE sh.show_id = ?""", (show_id,)).fetchone()
    if not info:
        return "Show not found", 404
    seats = db().execute("""
        SELECT s.seat_id, s.row_label, s.seat_no, s.category,
               ROUND(? * sc.multiplier, 2) AS price,
               bs.seat_id IS NOT NULL AS taken
        FROM seat s
        JOIN seat_category sc ON sc.category = s.category
        LEFT JOIN booking_seat bs ON bs.seat_id = s.seat_id AND bs.show_id = ?
        WHERE s.screen_id = ?
        ORDER BY s.row_label DESC, s.seat_no""",
        (info["base_price"], show_id, info["screen_id"])).fetchall()
    rows = {}
    for s in seats:
        rows.setdefault(s["row_label"], []).append(s)
    return render_template("show.html", info=info, rows=rows)


# ------------------------------------------------------------------ book (transaction)
@app.route("/book/<int:show_id>", methods=["POST"])
def book(show_id):
    seat_ids = [int(x) for x in request.form.getlist("seat")]
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    method = request.form.get("method", "UPI")
    if not seat_ids or not name or not re.match(r"[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        flash("Pick at least one seat and enter a valid name and email.")
        return redirect(url_for("show", show_id=show_id))
    con = db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    try:
        with con:   # BEGIN ... COMMIT, or ROLLBACK if anything fails
            cust = con.execute("SELECT customer_id FROM customer WHERE email = ?", (email,)).fetchone()
            if cust:
                cust_id = cust[0]
            else:
                city = con.execute("""SELECT t.city_id FROM show sh JOIN screen sc USING (screen_id)
                                      JOIN theatre t USING (theatre_id) WHERE show_id = ?""",
                                   (show_id,)).fetchone()[0]
                cust_id = con.execute(
                    "INSERT INTO customer (name, email, phone, city_id, joined_on) VALUES (?,?,?,?,date('now'))",
                    (name, email, "0000000000", city)).lastrowid
            b_id = con.execute(
                "INSERT INTO booking (customer_id, show_id, booked_at, status) VALUES (?,?,?, 'CONFIRMED')",
                (cust_id, show_id, now)).lastrowid
            total = 0
            for sid in seat_ids:
                price = con.execute("""SELECT ROUND(sh.base_price * c.multiplier, 2)
                                       FROM seat s JOIN seat_category c USING (category), show sh
                                       WHERE s.seat_id = ? AND sh.show_id = ?""", (sid, show_id)).fetchone()[0]
                # PRIMARY KEY (show_id, seat_id) rejects a seat that is already sold
                con.execute("INSERT INTO booking_seat (show_id, seat_id, booking_id, price) VALUES (?,?,?,?)",
                            (show_id, sid, b_id, price))
                total += price
            con.execute("INSERT INTO payment (booking_id, amount, method, paid_at, status) VALUES (?,?,?,?, 'SUCCESS')",
                        (b_id, round(total, 2), method, now))
    except sqlite3.IntegrityError as e:
        flash(f"Booking failed, nothing was charged: one of those seats was just taken ({e}).")
        return redirect(url_for("show", show_id=show_id))
    flash(f"Booking #{b_id} confirmed: {len(seat_ids)} seat(s), Rs. {total:.2f} paid by {method}.")
    return redirect(url_for("my_bookings", email=email))


@app.route("/my-bookings")
def my_bookings():
    email = request.args.get("email", "").strip().lower()
    bookings = []
    if email:
        bookings = db().execute("""
            SELECT b.booking_id, b.status, b.booked_at, m.title, t.name AS theatre,
                   strftime('%d %b %Y, %H:%M', sh.show_start) AS show_time,
                   p.amount, p.method, p.status AS pay_status,
                   (SELECT GROUP_CONCAT(s.row_label || s.seat_no, ', ')
                      FROM booking_seat bs JOIN seat s ON s.seat_id = bs.seat_id
                     WHERE bs.booking_id = b.booking_id) AS seats
            FROM booking b
            JOIN customer cu ON cu.customer_id = b.customer_id
            JOIN show sh     ON sh.show_id = b.show_id
            JOIN movie m     ON m.movie_id = sh.movie_id
            JOIN screen sc   ON sc.screen_id = sh.screen_id
            JOIN theatre t   ON t.theatre_id = sc.theatre_id
            JOIN payment p   ON p.booking_id = b.booking_id
            WHERE cu.email = ?
            ORDER BY b.booked_at DESC""", (email,)).fetchall()
    return render_template("bookings.html", email=email, bookings=bookings)


@app.route("/cancel/<int:booking_id>", methods=["POST"])
def cancel(booking_id):
    con = db()
    with con:
        # the trigger trg_booking_cancel frees the seats and refunds the payment
        con.execute("UPDATE booking SET status = 'CANCELLED' WHERE booking_id = ?", (booking_id,))
    flash(f"Booking #{booking_id} cancelled. Seats released and payment refunded.")
    return redirect(url_for("my_bookings", email=request.form.get("email", "")))


# ------------------------------------------------------------------ reports
@app.route("/reports")
def reports():
    sys.path.insert(0, ROOT)
    from run_queries import load_queries
    queries = load_queries()
    pick = request.args.get("q", "Q3")
    results = None
    for qid, title, sql in queries:
        if qid == pick:
            cur = db().execute(sql)
            results = {"id": qid, "title": title, "sql": sql,
                       "cols": [d[0] for d in cur.description], "rows": cur.fetchall()}
    return render_template("reports.html", queries=queries, results=results, pick=pick)


if __name__ == "__main__":
    if not os.path.exists(DB):
        sys.exit("cinebook.db not found - run:  python generate_data.py")
    app.run(debug=True)
