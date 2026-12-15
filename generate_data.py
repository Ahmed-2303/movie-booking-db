"""
generate_data.py - creates cinebook.db and fills it with realistic sample data.

Everything is made up by the team (no real customers). A fixed random seed
means every run creates exactly the same database.

    python generate_data.py           -> cinebook.db  (about 10 seconds)

What it creates (one month, 1-30 Nov 2026):
  4 cities, 8 theatres, 20 screens, ~2,000 seats, 18 movies, 10 genres,
  ~2,600 shows, 12,000 customers, ~35,000 bookings, ~89,000 tickets.
Demand is higher on weekends, in evening shows and for popular movies, and
falls as a movie gets older - so the analysis has real patterns to find.
"""
import os
import random
import sqlite3
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(ROOT, "cinebook.db")
rng = random.Random(2026)

CITIES = [("Bengaluru", "Karnataka"), ("Mysuru", "Karnataka"),
          ("Hyderabad", "Telangana"), ("Chennai", "Tamil Nadu")]
# name, city index, [(screen_type, rows, seats_per_row), ...]
THEATRES = [
    ("Starlight Cinemas Koramangala", 0, [("IMAX", 12, 14), ("2D", 10, 12), ("3D", 10, 12), ("2D", 8, 10)]),
    ("Galaxy Multiplex Whitefield",   0, [("2D", 10, 12), ("3D", 10, 12), ("2D", 8, 10)]),
    ("Orion Screens Jayanagar",       0, [("2D", 9, 12), ("2D", 8, 10)]),
    ("Palace Talkies Mysuru",         1, [("2D", 10, 12), ("2D", 8, 10)]),
    ("Charminar Cineplex",            2, [("IMAX", 12, 14), ("2D", 10, 12), ("3D", 9, 12)]),
    ("Hitech City Movies",            2, [("2D", 9, 12), ("2D", 8, 10)]),
    ("Marina Pictures T Nagar",       3, [("2D", 10, 12), ("3D", 9, 12)]),
    ("Velachery Grand Cinemas",       3, [("2D", 9, 12), ("2D", 8, 10)]),
]
GENRES = ["Action", "Drama", "Comedy", "Thriller", "Romance", "Sci-Fi",
          "Horror", "Family", "Animation", "Crime"]
# title, language, minutes, cert, release (Nov day; <=0 means Oct), popularity, genres
MOVIES = [
    ("Kaveri Rising",        "Kannada",   152, "UA", -10, 0.85, ["Action", "Drama"]),
    ("Namma Ooru Express",   "Kannada",   138, "U",    7, 0.70, ["Comedy", "Family"]),
    ("Silent Signal",        "English",   128, "UA",   1, 0.75, ["Thriller", "Sci-Fi"]),
    ("Monsoon Letters",      "Hindi",     141, "U",  -17, 0.45, ["Romance", "Drama"]),
    ("The Last Orbit",       "English",   165, "UA",  14, 0.95, ["Sci-Fi", "Action"]),
    ("Gully Kings 2",        "Hindi",     147, "UA",   1, 0.80, ["Action", "Crime"]),
    ("Pushpaka Vimana",      "Telugu",    170, "UA",   7, 0.90, ["Action", "Drama"]),
    ("Biryani Diaries",      "Telugu",    126, "U",  -3, 0.50, ["Comedy", "Family"]),
    ("Chennai Nights",       "Tamil",     144, "A",    1, 0.65, ["Crime", "Thriller"]),
    ("Vetri",                "Tamil",     158, "UA",  21, 0.85, ["Action", "Drama"]),
    ("Little Robo",          "English",   102, "U",  -24, 0.40, ["Animation", "Family"]),
    ("Haunted Haveli",       "Hindi",     119, "A",   14, 0.55, ["Horror", "Thriller"]),
    ("Kadal Kathakal",       "Malayalam", 133, "U",    7, 0.45, ["Drama", "Romance"]),
    ("Code Red",             "English",   124, "UA", -10, 0.50, ["Thriller", "Crime"]),
    ("Maduve Mane",          "Kannada",   135, "U",   21, 0.60, ["Comedy", "Family", "Romance"]),
    ("Desert Storm",         "Hindi",     150, "UA",  28, 0.80, ["Action"]),
    ("Paper Planes",         "English",   110, "U",  -3, 0.35, ["Animation", "Comedy"]),
    ("Ghost Protocol Zero",  "Telugu",    140, "A",   14, 0.60, ["Horror", "Action"]),
]
# preferred languages per city (weight multipliers)
CITY_LANG = {
    0: {"Kannada": 1.3, "English": 1.2, "Hindi": 1.0, "Telugu": 0.6, "Tamil": 0.6, "Malayalam": 0.6},
    1: {"Kannada": 1.6, "English": 0.6, "Hindi": 0.7, "Telugu": 0.3, "Tamil": 0.3, "Malayalam": 0.4},
    2: {"Telugu": 1.6, "Hindi": 1.0, "English": 0.9, "Kannada": 0.3, "Tamil": 0.4, "Malayalam": 0.3},
    3: {"Tamil": 1.6, "English": 1.0, "Hindi": 0.5, "Telugu": 0.5, "Kannada": 0.2, "Malayalam": 0.7},
}
SHOW_TIMES = ["10:00", "13:30", "17:00", "20:30"]
TIME_DEMAND = {"10:00": 0.45, "13:30": 0.65, "17:00": 0.85, "20:30": 1.0, "23:15": 0.55}
BASE_PRICE = {"2D": 180, "3D": 230, "IMAX": 350}
FIRST = ["Aarav", "Diya", "Rohan", "Ananya", "Karthik", "Sneha", "Vikram", "Priya", "Arjun",
         "Meera", "Rahul", "Kavya", "Siddharth", "Pooja", "Nikhil", "Divya", "Aditya", "Lakshmi",
         "Varun", "Neha", "Suresh", "Harini", "Manoj", "Shruti", "Akash", "Bhavana", "Ganesh",
         "Ishita", "Tarun", "Swathi", "Imran", "Fatima", "John", "Mary", "Ravi", "Sahana"]
LAST = ["Sharma", "Reddy", "Iyer", "Gowda", "Rao", "Nair", "Kumar", "Patel", "Singh", "Shetty",
        "Menon", "Naidu", "Hegde", "Pillai", "Das", "Khan", "Joseph", "Bhat", "Verma", "Murthy"]
START, DAYS = date(2026, 11, 1), 30
N_CUSTOMERS = 12000


def main():
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(open(os.path.join(ROOT, "sql", "schema.sql")).read())
    cur = con.cursor()

    cur.executemany("INSERT INTO city VALUES (?,?,?)", [(i + 1, n, s) for i, (n, s) in enumerate(CITIES)])
    cur.executemany("INSERT INTO seat_category VALUES (?,?)", [("Silver", 1.0), ("Gold", 1.3), ("Recliner", 2.0)])
    cur.executemany("INSERT INTO genre VALUES (?,?)", [(i + 1, g) for i, g in enumerate(GENRES)])

    # theatres, screens, seats
    screens = []          # (screen_id, theatre_id, city_idx, type, [seat ids by category])
    sid = seat_id = 0
    for t_id, (tname, city_idx, scr) in enumerate(THEATRES, start=1):
        cur.execute("INSERT INTO theatre VALUES (?,?,?,?)",
                    (t_id, tname, city_idx + 1, f"{rng.randint(1, 200)}, Main Road, {CITIES[city_idx][0]}"))
        for no, (stype, rows, per_row) in enumerate(scr, start=1):
            sid += 1
            cur.execute("INSERT INTO screen VALUES (?,?,?,?)", (sid, t_id, no, stype))
            seats = []
            for r in range(rows):
                label = chr(ord("A") + r)
                cat = "Silver" if r < 3 else ("Recliner" if r == rows - 1 else "Gold")
                for n in range(1, per_row + 1):
                    seat_id += 1
                    seats.append((seat_id, cat))
                    cur.execute("INSERT INTO seat VALUES (?,?,?,?,?)", (seat_id, sid, label, n, cat))
            screens.append((sid, t_id, city_idx, stype, seats))

    # movies
    genre_id = {g: i + 1 for i, g in enumerate(GENRES)}
    for m_id, (title, lang, mins, cert, rel, _pop, gs) in enumerate(MOVIES, start=1):
        rd = START + timedelta(days=rel - 1)
        cur.execute("INSERT INTO movie VALUES (?,?,?,?,?,?)", (m_id, title, lang, mins, cert, rd.isoformat()))
        cur.executemany("INSERT INTO movie_genre VALUES (?,?)", [(m_id, genre_id[g]) for g in gs])

    # customers
    customers_by_city = {i: [] for i in range(len(CITIES))}
    for c_id in range(1, N_CUSTOMERS + 1):
        city_idx = rng.choices(range(4), weights=[45, 12, 25, 18])[0]
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        email = f"{name.lower().replace(' ', '.')}{c_id}@example.com"
        phone = f"9{rng.randint(100000000, 999999999)}"
        joined = START - timedelta(days=rng.randint(0, 900))
        cur.execute("INSERT INTO customer VALUES (?,?,?,?,?,?)",
                    (c_id, name, email, phone, city_idx + 1, joined.isoformat()))
        loyalty = min(rng.paretovariate(2.2), 12)  # a few customers book a lot
        customers_by_city[city_idx].append((c_id, loyalty))

    # shows + bookings
    show_id = booking_id = 0
    for day in range(DAYS):
        d = START + timedelta(days=day)
        weekend = d.weekday() >= 4                 # Fri, Sat, Sun
        for (scr_id, t_id, city_idx, stype, seats) in screens:
            running = [i for i, m in enumerate(MOVIES) if m[4] - 1 <= day]
            times = SHOW_TIMES + (["23:15"] if weekend and stype != "IMAX" else [])
            for tm in times:
                # choose movie weighted by popularity, city language, freshness
                def weight(i):
                    title, lang, mins, cert, rel, pop, gs = MOVIES[i]
                    age = day - (rel - 1)
                    fresh = max(0.25, 1.0 - age / 40)
                    boost = 1.4 if stype == "IMAX" and ("Action" in gs or "Sci-Fi" in gs) else 1.0
                    return pop * CITY_LANG[city_idx][lang] * fresh * boost
                m_idx = rng.choices(running, weights=[weight(i) for i in running])[0]
                show_id += 1
                start = datetime.combine(d, datetime.strptime(tm, "%H:%M").time())
                price = BASE_PRICE[stype] * (1.2 if weekend and tm in ("17:00", "20:30") else 1.0)
                cur.execute("INSERT INTO show VALUES (?,?,?,?,?)",
                            (show_id, m_idx + 1, scr_id, start.strftime("%Y-%m-%d %H:%M"), price))

                # how full will this show be?
                demand = weight(m_idx) * TIME_DEMAND[tm] * (1.35 if weekend else 0.85)
                target = min(0.98, max(0.03, rng.gauss(demand * 0.75, 0.12)))
                free = {"Silver": [], "Gold": [], "Recliner": []}
                for s_id, cat in seats:
                    free[cat].append(s_id)
                to_sell = int(target * len(seats))
                pool = customers_by_city[city_idx]
                while to_sell > 0:
                    n = min(to_sell, rng.choices([1, 2, 3, 4, 5, 6], weights=[12, 40, 18, 20, 6, 4])[0])
                    cat = rng.choices(["Silver", "Gold", "Recliner"], weights=[25, 60, 15])[0]
                    if len(free[cat]) < n:
                        cat = max(free, key=lambda k: len(free[k]))
                        if len(free[cat]) < n:
                            break
                    chosen = [free[cat].pop(rng.randrange(len(free[cat]))) for _ in range(n)]
                    to_sell -= n
                    cust = rng.choices(pool, weights=[w for _, w in pool])[0][0]
                    # booked between 0 and 4 days before the show, at realistic hours
                    days_before = rng.choices([0, 1, 2, 3, 4], weights=[45, 25, 15, 9, 6])[0]
                    hour = rng.choices(range(7, 24), weights=[1, 2, 3, 4, 5, 7, 8, 6, 5, 5, 6, 8, 10, 11, 9, 6, 3])[0]
                    booked = datetime.combine(d - timedelta(days=days_before), datetime.min.time()) \
                        + timedelta(hours=hour, minutes=rng.randint(0, 59))
                    if booked >= start - timedelta(minutes=15):
                        booked = start - timedelta(minutes=rng.randint(20, 180))
                    booking_id += 1
                    cur.execute("INSERT INTO booking VALUES (?,?,?,?,?)",
                                (booking_id, cust, show_id, booked.strftime("%Y-%m-%d %H:%M"), "CONFIRMED"))
                    mult = {"Silver": 1.0, "Gold": 1.3, "Recliner": 2.0}[cat]
                    cur.executemany("INSERT INTO booking_seat VALUES (?,?,?,?)",
                                    [(show_id, s, booking_id, round(price * mult, 2)) for s in chosen])
                    method = rng.choices(["UPI", "Card", "Wallet", "NetBanking"], weights=[55, 22, 13, 10])[0]
                    amount = round(price * mult * n, 2)
                    cur.execute("INSERT INTO payment VALUES (?,?,?,?,?,?)",
                                (booking_id, booking_id, amount, method,
                                 booked.strftime("%Y-%m-%d %H:%M"), "SUCCESS"))
                    if rng.random() < 0.05:            # ~5% cancel later
                        cur.execute("UPDATE booking SET status='CANCELLED' WHERE booking_id=?", (booking_id,))
    con.commit()
    for t in ("city", "theatre", "screen", "seat", "movie", "genre", "show", "customer",
              "booking", "booking_seat", "payment"):
        print(f"{t:<13}{con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>8} rows")
    con.execute("VACUUM")
    con.close()
    print("created", DB)


if __name__ == "__main__":
    main()
