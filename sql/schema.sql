-- =====================================================================
--  CineBook - Movie Ticket Booking Database          (SQLite, 3NF)
--  AMCAT Winter Training 2026 - One-Week DBMS Analysis Project
-- =====================================================================
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS payment;
DROP TABLE IF EXISTS booking_seat;
DROP TABLE IF EXISTS booking;
DROP TABLE IF EXISTS customer;
DROP TABLE IF EXISTS show;
DROP TABLE IF EXISTS movie_genre;
DROP TABLE IF EXISTS genre;
DROP TABLE IF EXISTS movie;
DROP TABLE IF EXISTS seat;
DROP TABLE IF EXISTS seat_category;
DROP TABLE IF EXISTS screen;
DROP TABLE IF EXISTS theatre;
DROP TABLE IF EXISTS city;

-- ---------------------------------------------------------------- places
CREATE TABLE city (
    city_id     INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    state       TEXT NOT NULL
);

CREATE TABLE theatre (
    theatre_id  INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    city_id     INTEGER NOT NULL REFERENCES city(city_id),
    address     TEXT NOT NULL
);

CREATE TABLE screen (
    screen_id   INTEGER PRIMARY KEY,
    theatre_id  INTEGER NOT NULL REFERENCES theatre(theatre_id),
    screen_no   INTEGER NOT NULL,
    screen_type TEXT NOT NULL CHECK (screen_type IN ('2D', '3D', 'IMAX')),
    UNIQUE (theatre_id, screen_no)
);

-- price multiplier depends only on the category -> own table (avoids a
-- transitive dependency seat_id -> category -> multiplier)
CREATE TABLE seat_category (
    category    TEXT PRIMARY KEY,
    multiplier  REAL NOT NULL CHECK (multiplier > 0)
);

CREATE TABLE seat (
    seat_id     INTEGER PRIMARY KEY,
    screen_id   INTEGER NOT NULL REFERENCES screen(screen_id),
    row_label   TEXT NOT NULL,
    seat_no     INTEGER NOT NULL,
    category    TEXT NOT NULL REFERENCES seat_category(category),
    UNIQUE (screen_id, row_label, seat_no)
);

-- ---------------------------------------------------------------- movies
CREATE TABLE movie (
    movie_id     INTEGER PRIMARY KEY,
    title        TEXT NOT NULL,
    language     TEXT NOT NULL,
    duration_min INTEGER NOT NULL CHECK (duration_min > 0),
    certificate  TEXT NOT NULL CHECK (certificate IN ('U', 'UA', 'A')),
    release_date DATE NOT NULL
);

CREATE TABLE genre (
    genre_id    INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE
);

-- a movie has many genres, a genre has many movies (M:N) -> link table
CREATE TABLE movie_genre (
    movie_id    INTEGER NOT NULL REFERENCES movie(movie_id),
    genre_id    INTEGER NOT NULL REFERENCES genre(genre_id),
    PRIMARY KEY (movie_id, genre_id)
);

CREATE TABLE show (
    show_id     INTEGER PRIMARY KEY,
    movie_id    INTEGER NOT NULL REFERENCES movie(movie_id),
    screen_id   INTEGER NOT NULL REFERENCES screen(screen_id),
    show_start  DATETIME NOT NULL,
    base_price  REAL NOT NULL CHECK (base_price > 0),
    UNIQUE (screen_id, show_start)          -- one show per screen per time
);

-- ---------------------------------------------------------------- people & orders
CREATE TABLE customer (
    customer_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL UNIQUE,
    phone       TEXT NOT NULL,
    city_id     INTEGER NOT NULL REFERENCES city(city_id),
    joined_on   DATE NOT NULL
);

CREATE TABLE booking (
    booking_id  INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customer(customer_id),
    show_id     INTEGER NOT NULL REFERENCES show(show_id),
    booked_at   DATETIME NOT NULL,
    status      TEXT NOT NULL DEFAULT 'CONFIRMED'
                CHECK (status IN ('CONFIRMED', 'CANCELLED'))
);

-- One row per seat sold. PRIMARY KEY (show_id, seat_id) makes it IMPOSSIBLE
-- to sell the same seat twice for the same show (no double booking).
CREATE TABLE booking_seat (
    show_id     INTEGER NOT NULL REFERENCES show(show_id),
    seat_id     INTEGER NOT NULL REFERENCES seat(seat_id),
    booking_id  INTEGER NOT NULL REFERENCES booking(booking_id) ON DELETE CASCADE,
    price       REAL NOT NULL CHECK (price > 0),
    PRIMARY KEY (show_id, seat_id)
);

CREATE TABLE payment (
    payment_id  INTEGER PRIMARY KEY,
    booking_id  INTEGER NOT NULL UNIQUE REFERENCES booking(booking_id),
    amount      REAL NOT NULL CHECK (amount >= 0),
    method      TEXT NOT NULL CHECK (method IN ('UPI', 'Card', 'NetBanking', 'Wallet')),
    paid_at     DATETIME NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('SUCCESS', 'REFUNDED'))
);

-- ---------------------------------------------------------------- integrity rules
-- the seat must belong to the screen where the show runs, and the
-- booking must be for the same show
CREATE TRIGGER trg_booking_seat_check
BEFORE INSERT ON booking_seat
BEGIN
    SELECT RAISE(ABORT, 'seat is not in this show''s screen')
    WHERE (SELECT screen_id FROM seat WHERE seat_id = NEW.seat_id)
       <> (SELECT screen_id FROM show WHERE show_id = NEW.show_id);
    SELECT RAISE(ABORT, 'booking is for a different show')
    WHERE (SELECT show_id FROM booking WHERE booking_id = NEW.booking_id) <> NEW.show_id;
END;

-- cancelling a booking frees its seats and marks the payment refunded
CREATE TRIGGER trg_booking_cancel
AFTER UPDATE OF status ON booking
WHEN NEW.status = 'CANCELLED' AND OLD.status = 'CONFIRMED'
BEGIN
    DELETE FROM booking_seat WHERE booking_id = NEW.booking_id;
    UPDATE payment SET status = 'REFUNDED' WHERE booking_id = NEW.booking_id;
END;

-- ---------------------------------------------------------------- indexes
CREATE INDEX idx_show_movie     ON show(movie_id);
CREATE INDEX idx_show_start     ON show(show_start);
CREATE INDEX idx_booking_cust   ON booking(customer_id);
CREATE INDEX idx_booking_show   ON booking(show_id);
CREATE INDEX idx_bseat_booking  ON booking_seat(booking_id);
CREATE INDEX idx_theatre_city   ON theatre(city_id);
