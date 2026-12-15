"""
run_queries.py - runs every query in sql/queries.sql on cinebook.db,
prints the result tables and saves each one to results/Qn.csv.

    python run_queries.py          # all queries
    python run_queries.py 4 8      # only Q4 and Q8
"""
import csv
import os
import re
import sqlite3
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))


def load_queries():
    text = open(os.path.join(ROOT, "sql", "queries.sql"), encoding="utf-8").read()
    parts = re.split(r"^-- @(Q\d+): (.*)$", text, flags=re.M)
    # parts = [header, id, title, sql, id, title, sql, ...]
    return [(parts[i], parts[i + 1].strip(), parts[i + 2].strip()) for i in range(1, len(parts), 3)]


def print_table(cols, rows, limit=15):
    shown = rows[:limit]
    widths = [max(len(str(c)), *(len(str(r[i])) for r in shown)) if shown else len(c)
              for i, c in enumerate(cols)]
    line = "  ".join(str(c).ljust(w) for c, w in zip(cols, widths))
    print(line); print("-" * len(line))
    for r in shown:
        print("  ".join(str(v).ljust(w) for v, w in zip(r, widths)))
    if len(rows) > limit:
        print(f"... ({len(rows)} rows total)")


def main():
    wanted = {f"Q{a}" for a in sys.argv[1:]}
    con = sqlite3.connect(os.path.join(ROOT, "cinebook.db"))
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    for qid, title, sql in load_queries():
        if wanted and qid not in wanted:
            continue
        t0 = time.perf_counter()
        cur = con.execute(sql)
        rows = cur.fetchall()
        ms = (time.perf_counter() - t0) * 1000
        cols = [d[0] for d in cur.description]
        print(f"\n=== {qid}: {title}   ({len(rows)} rows, {ms:.1f} ms)")
        print_table(cols, rows)
        with open(os.path.join(ROOT, "results", f"{qid}.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(cols); w.writerows(rows)


if __name__ == "__main__":
    main()
