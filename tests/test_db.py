"""
Database tests - run with:  python tests/test_db.py
Works on a temporary copy, so cinebook.db is not changed.
Checks the rules the schema must enforce.
"""
import os
import shutil
import sqlite3
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fresh():
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    shutil.copy(os.path.join(ROOT, "cinebook.db"), path)
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def expect_error(con, sql, params=()):
    try:
        con.execute(sql, params)
    except sqlite3.DatabaseError as e:
        return str(e)
    raise AssertionError("expected an error for: " + sql)


def test_no_double_booking():
    con = fresh()
    show, seat, booking = con.execute(
        "SELECT show_id, seat_id, booking_id FROM booking_seat LIMIT 1").fetchone()
    msg = expect_error(con, "INSERT INTO booking_seat VALUES (?,?,?,100)", (show, seat, booking))
    assert "UNIQUE" in msg


def test_seat_must_be_in_show_screen():
    con = fresh()
    b_id, show = con.execute("SELECT booking_id, show_id FROM booking LIMIT 1").fetchone()
    other_seat = con.execute("""SELECT seat_id FROM seat WHERE screen_id <>
                                (SELECT screen_id FROM show WHERE show_id = ?) LIMIT 1""", (show,)).fetchone()[0]
    assert "screen" in expect_error(con, "INSERT INTO booking_seat VALUES (?,?,?,100)", (show, other_seat, b_id))


def test_foreign_keys_and_checks():
    con = fresh()
    expect_error(con, "INSERT INTO booking (customer_id, show_id, booked_at) VALUES (999999, 1, '2026-11-01')")
    expect_error(con, "INSERT INTO screen (theatre_id, screen_no, screen_type) VALUES (1, 99, '4DX')")
    expect_error(con, "INSERT INTO customer (name,email,phone,city_id,joined_on) "
                      "SELECT 'x', email, '1', 1, '2026-01-01' FROM customer LIMIT 1")   # duplicate email


def test_cancel_frees_seats_and_refunds():
    con = fresh()
    b_id = con.execute("SELECT booking_id FROM booking WHERE status='CONFIRMED' LIMIT 1").fetchone()[0]
    con.execute("UPDATE booking SET status='CANCELLED' WHERE booking_id=?", (b_id,))
    assert con.execute("SELECT COUNT(*) FROM booking_seat WHERE booking_id=?", (b_id,)).fetchone()[0] == 0
    assert con.execute("SELECT status FROM payment WHERE booking_id=?", (b_id,)).fetchone()[0] == "REFUNDED"


def test_payment_matches_seats():
    con = fresh()
    bad = con.execute("""SELECT COUNT(*) FROM booking b JOIN payment p USING (booking_id)
                         WHERE b.status='CONFIRMED' AND ABS(p.amount -
                         (SELECT SUM(price) FROM booking_seat bs WHERE bs.booking_id=b.booking_id)) > 0.05""").fetchone()[0]
    assert bad == 0, bad


def test_all_queries_run():
    import sys
    sys.path.insert(0, ROOT)
    from run_queries import load_queries
    con = fresh()
    qs = load_queries()
    assert len(qs) >= 15
    for qid, _t, sql in qs:
        assert con.execute(sql).fetchall(), qid + " returned no rows"


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t(); print("PASS", t.__name__)
    print(f"All {len(tests)} tests passed.")
