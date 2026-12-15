-- =====================================================================
--  CineBook - analysis queries (18 queries)
--  Each query starts with a line "-- @Qn: title". run_queries.py runs them all.
--  J = uses JOINs, W = uses WINDOW functions, C = uses CTE / subquery
-- =====================================================================

-- @Q1: Upcoming evening shows of 'The Last Orbit' in Bengaluru on 28 Nov  [J]
SELECT t.name AS theatre, sc.screen_no, sc.screen_type,
       strftime('%H:%M', sh.show_start) AS starts, sh.base_price
FROM show sh
JOIN movie   m  ON m.movie_id   = sh.movie_id
JOIN screen  sc ON sc.screen_id = sh.screen_id
JOIN theatre t  ON t.theatre_id = sc.theatre_id
JOIN city    c  ON c.city_id    = t.city_id
WHERE m.title = 'The Last Orbit' AND c.name = 'Bengaluru'
  AND date(sh.show_start) = '2026-11-28' AND time(sh.show_start) >= '17:00'
ORDER BY sh.show_start, t.name;

-- @Q2: Seats still free in each category for show 2500  [J]
SELECT s.category, COUNT(*) AS total_seats,
       COUNT(bs.seat_id) AS sold,
       COUNT(*) - COUNT(bs.seat_id) AS free
FROM show sh
JOIN seat s ON s.screen_id = sh.screen_id
LEFT JOIN booking_seat bs ON bs.seat_id = s.seat_id AND bs.show_id = sh.show_id
WHERE sh.show_id = 2500
GROUP BY s.category
ORDER BY total_seats DESC;

-- @Q3: Top 10 movies by revenue and tickets  [J]
SELECT m.title, m.language,
       COUNT(*)              AS tickets,
       ROUND(SUM(bs.price))  AS revenue
FROM booking_seat bs
JOIN show  sh ON sh.show_id  = bs.show_id
JOIN movie m  ON m.movie_id  = sh.movie_id
GROUP BY m.movie_id
ORDER BY revenue DESC
LIMIT 10;

-- @Q4: Number 1 and 2 movie in every city  [J W]
WITH city_movie AS (
    SELECT c.name AS city, m.title, COUNT(*) AS tickets
    FROM booking_seat bs
    JOIN show sh    ON sh.show_id    = bs.show_id
    JOIN movie m    ON m.movie_id    = sh.movie_id
    JOIN screen sc  ON sc.screen_id  = sh.screen_id
    JOIN theatre t  ON t.theatre_id  = sc.theatre_id
    JOIN city c     ON c.city_id     = t.city_id
    GROUP BY c.city_id, m.movie_id
)
SELECT city, title, tickets, rnk
FROM (SELECT *, RANK() OVER (PARTITION BY city ORDER BY tickets DESC) AS rnk FROM city_movie)
WHERE rnk <= 2
ORDER BY city, rnk;

-- @Q5: Peak BOOKING hours - when do customers book?  [C]
SELECT CAST(strftime('%H', booked_at) AS INTEGER) AS hour_of_day,
       COUNT(*) AS bookings
FROM booking
GROUP BY hour_of_day
ORDER BY hour_of_day;

-- @Q6: Average occupancy by show time  [J C]
WITH occ AS (
    SELECT sh.show_id, strftime('%H:%M', sh.show_start) AS show_time,
           (SELECT COUNT(*) FROM booking_seat bs WHERE bs.show_id = sh.show_id) * 1.0
         / (SELECT COUNT(*) FROM seat s WHERE s.screen_id = sh.screen_id) AS occupancy
    FROM show sh
)
SELECT show_time, COUNT(*) AS shows, ROUND(AVG(occupancy) * 100, 1) AS avg_occupancy_pct
FROM occ GROUP BY show_time ORDER BY show_time;

-- @Q7: Tickets and revenue by day of week  [J]
SELECT CASE strftime('%w', sh.show_start)
         WHEN '0' THEN 'Sun' WHEN '1' THEN 'Mon' WHEN '2' THEN 'Tue' WHEN '3' THEN 'Wed'
         WHEN '4' THEN 'Thu' WHEN '5' THEN 'Fri' ELSE 'Sat' END AS day,
       COUNT(DISTINCT date(sh.show_start)) AS days_in_month,
       ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT date(sh.show_start))) AS avg_tickets_per_day,
       ROUND(SUM(bs.price) / COUNT(DISTINCT date(sh.show_start))) AS avg_revenue_per_day
FROM booking_seat bs JOIN show sh ON sh.show_id = bs.show_id
GROUP BY strftime('%w', sh.show_start)
ORDER BY (strftime('%w', sh.show_start) + 6) % 7;

-- @Q8: Daily revenue with running total and 7-day moving average  [J W]
WITH daily AS (
    SELECT date(sh.show_start) AS day, ROUND(SUM(bs.price)) AS revenue
    FROM booking_seat bs JOIN show sh ON sh.show_id = bs.show_id
    GROUP BY day
)
SELECT day, revenue,
       SUM(revenue) OVER (ORDER BY day)                                   AS running_total,
       ROUND(AVG(revenue) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)) AS moving_avg_7d
FROM daily ORDER BY day;

-- @Q9: Top 10 customers by spend, with rank  [J W]
SELECT DENSE_RANK() OVER (ORDER BY SUM(p.amount) DESC) AS rnk,
       cu.name, ci.name AS city,
       COUNT(*) AS bookings, ROUND(SUM(p.amount)) AS total_spent
FROM payment p
JOIN booking  b  ON b.booking_id   = p.booking_id
JOIN customer cu ON cu.customer_id = b.customer_id
JOIN city     ci ON ci.city_id     = cu.city_id
WHERE p.status = 'SUCCESS'
GROUP BY cu.customer_id
ORDER BY total_spent DESC
LIMIT 10;

-- @Q10: Average gap (days) between a customer's bookings  [W C]
WITH gaps AS (
    SELECT customer_id,
           julianday(booked_at) - julianday(LAG(booked_at) OVER (PARTITION BY customer_id ORDER BY booked_at)) AS gap
    FROM booking WHERE status = 'CONFIRMED'
)
SELECT ROUND(AVG(gap), 2) AS avg_days_between_bookings,
       ROUND(MIN(gap), 2) AS min_gap, ROUND(MAX(gap), 2) AS max_gap,
       COUNT(DISTINCT customer_id) AS repeat_customers
FROM gaps WHERE gap IS NOT NULL;

-- @Q11: Genre popularity (movie can have many genres)  [J]
SELECT g.name AS genre, COUNT(*) AS tickets, ROUND(SUM(bs.price)) AS revenue
FROM booking_seat bs
JOIN show sh         ON sh.show_id  = bs.show_id
JOIN movie_genre mg  ON mg.movie_id = sh.movie_id
JOIN genre g         ON g.genre_id  = mg.genre_id
GROUP BY g.genre_id ORDER BY tickets DESC;

-- @Q12: Revenue share of each seat category  [J W]
SELECT s.category, COUNT(*) AS tickets, ROUND(SUM(bs.price)) AS revenue,
       ROUND(100.0 * SUM(bs.price) / SUM(SUM(bs.price)) OVER (), 1) AS revenue_share_pct,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS ticket_share_pct
FROM booking_seat bs JOIN seat s ON s.seat_id = bs.seat_id
GROUP BY s.category ORDER BY revenue DESC;

-- @Q13: Cancellation rate per theatre  [J]
SELECT t.name AS theatre,
       COUNT(*) AS bookings,
       SUM(b.status = 'CANCELLED') AS cancelled,
       ROUND(100.0 * SUM(b.status = 'CANCELLED') / COUNT(*), 2) AS cancel_rate_pct
FROM booking b
JOIN show sh   ON sh.show_id   = b.show_id
JOIN screen sc ON sc.screen_id = sh.screen_id
JOIN theatre t ON t.theatre_id = sc.theatre_id
GROUP BY t.theatre_id ORDER BY cancel_rate_pct DESC;

-- @Q14: Payment method share  [W]
SELECT method, COUNT(*) AS payments,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct,
       ROUND(AVG(amount)) AS avg_amount
FROM payment GROUP BY method ORDER BY payments DESC;

-- @Q15: Theatre occupancy compared with its city average  [J W C]
WITH th AS (
    SELECT c.name AS city, t.name AS theatre,
           COUNT(bs.seat_id) * 1.0 AS sold,
           (SELECT SUM(cnt) FROM (SELECT COUNT(*) AS cnt FROM seat s2
                                  JOIN screen sc2 ON sc2.screen_id = s2.screen_id
                                  JOIN show sh2 ON sh2.screen_id = sc2.screen_id
                                  WHERE sc2.theatre_id = t.theatre_id
                                  GROUP BY sh2.show_id)) AS capacity
    FROM theatre t
    JOIN city c          ON c.city_id = t.city_id
    JOIN screen sc       ON sc.theatre_id = t.theatre_id
    JOIN show sh         ON sh.screen_id = sc.screen_id
    LEFT JOIN booking_seat bs ON bs.show_id = sh.show_id
    GROUP BY t.theatre_id
)
SELECT city, theatre, ROUND(100 * sold / capacity, 1) AS occupancy_pct,
       ROUND(100 * AVG(sold / capacity) OVER (PARTITION BY city), 1) AS city_avg_pct,
       CASE WHEN sold / capacity >= AVG(sold / capacity) OVER (PARTITION BY city)
            THEN 'above' ELSE 'below' END AS vs_city
FROM th ORDER BY city, occupancy_pct DESC;

-- @Q16: One-time vs repeat customers  [C]
WITH per_cust AS (
    SELECT cu.customer_id, COUNT(b.booking_id) AS n
    FROM customer cu LEFT JOIN booking b ON b.customer_id = cu.customer_id
    GROUP BY cu.customer_id
)
SELECT CASE WHEN n = 0 THEN 'never booked' WHEN n = 1 THEN 'one-time'
            WHEN n <= 10 THEN '2-10 bookings' WHEN n <= 50 THEN '11-50 bookings'
            ELSE '50+ bookings' END AS segment,
       COUNT(*) AS customers
FROM per_cust GROUP BY segment ORDER BY MIN(n);

-- @Q17: Customer spend quartiles (NTILE)  [J W C]
WITH spend AS (
    SELECT b.customer_id, SUM(p.amount) AS spent
    FROM payment p JOIN booking b ON b.booking_id = p.booking_id
    WHERE p.status = 'SUCCESS' GROUP BY b.customer_id
)
SELECT quartile, COUNT(*) AS customers, ROUND(MIN(spent)) AS min_spent,
       ROUND(MAX(spent)) AS max_spent, ROUND(SUM(spent)) AS total_spent,
       ROUND(100.0 * SUM(spent) / (SELECT SUM(spent) FROM spend), 1) AS share_of_revenue_pct
FROM (SELECT *, NTILE(4) OVER (ORDER BY spent DESC) AS quartile FROM spend)
GROUP BY quartile ORDER BY quartile;

-- @Q18: Week-over-week tickets after release (movies released 1-14 Nov)  [J W C]
WITH weekly AS (
    SELECT m.title,
           CAST((julianday(date(sh.show_start)) - julianday(m.release_date)) / 7 AS INTEGER) + 1 AS week,
           COUNT(*) AS tickets
    FROM booking_seat bs JOIN show sh ON sh.show_id = bs.show_id
    JOIN movie m ON m.movie_id = sh.movie_id
    WHERE m.release_date >= '2026-11-01' AND m.release_date <= '2026-11-14'
    GROUP BY m.movie_id, week
)
SELECT title, week, tickets,
       LAG(tickets) OVER (PARTITION BY title ORDER BY week) AS prev_week,
       ROUND(100.0 * (tickets - LAG(tickets) OVER (PARTITION BY title ORDER BY week))
             / LAG(tickets) OVER (PARTITION BY title ORDER BY week), 1) AS change_pct
FROM weekly WHERE week <= 2 ORDER BY title, week;
