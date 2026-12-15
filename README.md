# CineBook – Movie Ticket Booking Database

**AMCAT Winter Training, December 2026 – One-Week Analysis Project (DBMS)**
Alliance School of Advanced Computing, Final Year (2023 Batch)

## Problem

Apps like BookMyShow sell thousands of seats every hour. The database behind them
must (1) never sell the same seat twice, (2) keep prices, shows and payments
consistent, and (3) answer business questions: *which movies earn most, when do
people book, which shows run empty?*

We studied how a ticket flows **customer → show → seats → payment**, designed a
normalised (3NF) database for it, filled it with one month of realistic sample
data, wrote **18 SQL analysis queries** (joins, CTEs, window functions) and built a
small **booking web app** on top.

## Data

Sample data **created by the team** with `generate_data.py` (fixed seed, so it is the
same on every machine). November 2026, 4 cities, 8 theatres, 20 screens.

| Table | Rows | | Table | Rows |
|---|---:|---|---|---:|
| city | 4 | | movie | 18 |
| theatre | 8 | | genre / movie_genre | 10 / 36 |
| screen | 20 | | show | 2,634 |
| seat | 2,196 | | customer | 12,000 |
| booking | 34,848 | | booking_seat (tickets) | 89,505 |
| payment | 34,848 | | | |

Demand follows real patterns: weekends, evening shows and new releases sell more.

## Database design

![ER diagram](docs/er_diagram.png)

13 tables, all in **Third Normal Form**:

- **1NF** – every column holds one value. A movie's genres are not stored as
  `"Action, Drama"`; they go in the link table `movie_genre`.
- **2NF** – no column depends on only part of a composite key
  (e.g. `movie_genre` has no extra columns; genre name lives in `genre`).
- **3NF** – no column depends on another non-key column.
  Seat price multiplier depends on the category, not on the seat, so it moved to
  `seat_category`. City name is in `city`, not repeated in `theatre` and `customer`.

Rules enforced **by the database itself**, not just by the app:

| Rule | How |
|---|---|
| A seat can be sold only once per show | `PRIMARY KEY (show_id, seat_id)` on `booking_seat` |
| The seat must be in the screen where the show runs | trigger `trg_booking_seat_check` |
| One show per screen per time | `UNIQUE (screen_id, show_start)` |
| Cancelling frees seats and refunds payment | trigger `trg_booking_cancel` |
| Valid values only | `CHECK` (screen type, status, price > 0, payment method) and foreign keys |
| Booking + seats + payment saved together or not at all | transaction in the app |

## How to run

Needs Python 3.9+ (SQLite is built in).

```bash
pip install -r requirements.txt

python generate_data.py      # 1. build cinebook.db (a ready copy is already in the repo)
python run_queries.py        # 2. run all 18 queries   -> results/Q1.csv ... Q18.csv
python run_queries.py 4 8    #    or only some of them
python make_charts.py        # 3. charts               -> charts/*.png
python tests/test_db.py      # 4. check constraints, triggers and queries
python app/app.py            # 5. web app at http://127.0.0.1:5000
```

You can also open `cinebook.db` in **DB Browser for SQLite** and paste any query
from `sql/queries.sql`.

## The 18 queries (`sql/queries.sql`)

| # | Question | Uses |
|---|---|---|
| Q1 | Evening shows of a movie in a city on a date | 5-table JOIN |
| Q2 | Free seats per category for a show | LEFT JOIN |
| Q3 | Top 10 movies by revenue | JOIN, GROUP BY |
| Q4 | No. 1 and 2 movie in every city | CTE, `RANK() OVER (PARTITION BY)` |
| Q5 | **Peak booking hours** | GROUP BY hour |
| Q6 | Occupancy by show time | CTE, sub-queries |
| Q7 | Tickets and revenue by weekday | JOIN, CASE |
| Q8 | Daily revenue, running total, 7-day moving average | `SUM OVER`, `AVG OVER (ROWS 6 PRECEDING)` |
| Q9 | Top 10 customers by spend | `DENSE_RANK()` |
| Q10 | Average days between a customer's bookings | `LAG()` |
| Q11 | Genre popularity (many-to-many) | JOIN through link table |
| Q12 | Revenue share of each seat category | `SUM() OVER ()` |
| Q13 | Cancellation rate per theatre | conditional SUM |
| Q14 | Payment method share | `SUM() OVER ()` |
| Q15 | Theatre occupancy vs city average | `AVG() OVER (PARTITION BY city)` |
| Q16 | One-time vs repeat customers | CTE, LEFT JOIN |
| Q17 | Customer spend quartiles | `NTILE(4)` |
| Q18 | Week-over-week drop after release | `LAG()` |

## Sample output (`python run_queries.py 4`)

```
=== Q4: Number 1 and 2 movie in every city  [J W]   (8 rows, 31.1 ms)
city       title                tickets  rnk
--------------------------------------------
Bengaluru  The Last Orbit       6758     1
Bengaluru  Silent Signal        6076     2
Chennai    Vetri                3844     1
...
```

## Key findings (November 2026 sample data)

- **₹2.78 crore** revenue from **89,505 tickets**; average occupancy **31%**.
- **Peak booking hours:** 12–1 pm (lunch) and 7–8 pm.
- **Fri–Sun** sell about **2× the tickets** of a weekday.
- **Evening (8:30 pm) shows are 38.5% full vs 19.8% for 10 am shows** → fewer morning
  shows or discounted morning prices.
- **Recliners** are 13% of tickets but 19% of revenue.
- **8 of 9** November releases lose **22–43% of tickets in their second week**.
- **UPI** is used for 55% of payments; **5%** of bookings are cancelled.
- Top 25% of customers bring **55%** of revenue → loyalty programme target.

![Peak hours](charts/1_peak_booking_hours.png)

## Web app

| Shows | Seat map |
|---|---|
| ![](docs/screenshots/1_shows.png) | ![](docs/screenshots/2_seat_map.png) |

## Project structure

```
sql/schema.sql        tables, keys, checks, triggers, indexes
sql/queries.sql       18 analysis queries
generate_data.py      builds cinebook.db with sample data
run_queries.py        runs queries -> results/*.csv
make_charts.py        results -> charts/*.png
app/                  Flask booking app (app.py + templates)
tests/test_db.py      tests for constraints, triggers, queries
docs/                 ER diagram, screenshots
```

## Team

| Name | Role |
|---|---|
| _Member 1_ | ER design and normalisation |
| _Member 2_ | Schema, sample data, triggers |
| _Member 3_ | SQL queries and analysis |
| _Member 4_ | Web app, report and presentation |
