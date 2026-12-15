"""
make_charts.py - draws the analysis charts from results/Qn.csv into charts/.
Run after run_queries.py:   python make_charts.py
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "charts")
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": MUTED, "axes.labelcolor": TEXT,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "axes.axisbelow": True, "figure.dpi": 150, "lines.linewidth": 2,
})


def read(q):
    with open(os.path.join(ROOT, "results", f"{q}.csv")) as f:
        return list(csv.DictReader(f))


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), facecolor="white")
    plt.close(fig)
    print("saved charts/" + name)


def title(ax, t):
    ax.set_title(t, color=TEXT, loc="left", fontsize=12)


def peak_hours():
    rows = read("Q5")
    hrs = [int(r["hour_of_day"]) for r in rows]
    n = [int(r["bookings"]) for r in rows]
    top = sorted(n, reverse=True)[:2]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(hrs, n, color=[ORANGE if v in top else BLUE for v in n], width=0.75)
    ax.set_xticks(hrs); ax.set_xticklabels([f"{h}" for h in hrs], fontsize=9)
    ax.set_xlabel("Hour of day when the booking was made")
    ax.set_ylabel("Bookings")
    title(ax, "Peak booking hours: lunch time (12-1 pm) and evening (7-8 pm)")
    save(fig, "1_peak_booking_hours.png")


def occupancy_by_time():
    rows = read("Q6")
    fig, ax = plt.subplots(figsize=(7, 4))
    x = [r["show_time"] for r in rows]
    y = [float(r["avg_occupancy_pct"]) for r in rows]
    bars = ax.bar(x, y, color=BLUE, width=0.6)
    for b, v in zip(bars, y):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v:.1f}%", ha="center", fontsize=9, color=TEXT)
    ax.set_ylabel("Average seats filled (%)"); ax.set_xlabel("Show start time")
    title(ax, "Evening shows fill twice as many seats as morning shows")
    save(fig, "2_occupancy_by_show_time.png")


def day_of_week():
    rows = read("Q7")
    fig, ax = plt.subplots(figsize=(7, 4))
    x = [r["day"] for r in rows]
    y = [float(r["avg_tickets_per_day"]) for r in rows]
    ax.bar(x, y, color=[ORANGE if d in ("Fri", "Sat", "Sun") else BLUE for d in x], width=0.6)
    ax.set_ylabel("Average tickets sold per day")
    title(ax, "Fri-Sun sell about twice the tickets of a weekday")
    save(fig, "3_tickets_by_weekday.png")


def daily_revenue():
    rows = read("Q8")
    days = [r["day"][-2:] for r in rows]
    rev = [float(r["revenue"]) / 1e5 for r in rows]
    ma = [float(r["moving_avg_7d"]) / 1e5 for r in rows]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(days, rev, color="#b6d5f8", width=0.75, label="Daily revenue")
    ax.plot(days, ma, color=ORANGE, label="7-day moving average")
    ax.set_xlabel("Day of November 2026"); ax.set_ylabel("Revenue (Rs. lakh)")
    ax.tick_params(axis="x", labelsize=8)
    ax.set_ylim(0, max(rev) * 1.25)
    ax.legend(frameon=False, loc="upper right", ncol=2)
    title(ax, "Daily revenue rises every weekend (window function: AVG OVER 7 rows)")
    save(fig, "4_daily_revenue.png")


def top_movies():
    rows = read("Q3")[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    names = [f"{r['title']} ({r['language']})" for r in rows]
    vals = [float(r["revenue"]) / 1e5 for r in rows]
    ax.barh(names, vals, color=BLUE, height=0.6)
    for i, v in enumerate(vals):
        ax.text(v + 0.3, i, f"{v:.1f}", va="center", fontsize=9, color=TEXT)
    ax.set_xlabel("Revenue (Rs. lakh)"); ax.grid(axis="y", visible=False)
    title(ax, "Top 10 movies by revenue, November 2026")
    save(fig, "5_top_movies.png")


def seat_categories():
    rows = read("Q12")
    fig, ax = plt.subplots(figsize=(7, 3.6))
    cats = [r["category"] for r in rows]
    t = [float(r["ticket_share_pct"]) for r in rows]
    rv = [float(r["revenue_share_pct"]) for r in rows]
    x = range(len(cats)); w = 0.38
    ax.bar([i - 0.2 for i in x], t, width=w, color=BLUE, label="Share of tickets")
    ax.bar([i + 0.2 for i in x], rv, width=w, color=ORANGE, label="Share of revenue")
    ax.set_xticks(list(x)); ax.set_xticklabels(cats)
    ax.set_ylabel("%"); ax.legend(frameon=False)
    title(ax, "Recliners: 13% of tickets but 19% of revenue")
    save(fig, "6_seat_category_share.png")


if __name__ == "__main__":
    peak_hours(); occupancy_by_time(); day_of_week()
    daily_revenue(); top_movies(); seat_categories()
