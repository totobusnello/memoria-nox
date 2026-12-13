"""Row count of every ordinary table (virtual tables are counted through their shadow tables) of one DB copy.
Usage: python3 -I table_counts.py <db> <out.json>   (read-only open; refuses a missing path)"""
import json, os, sqlite3, sys

db, out = sys.argv[1], sys.argv[2]
if not os.path.isfile(db):
    sys.exit(f"no such file: {db}")
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
tables = [n for (n, sql) in con.execute(
    "SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name")
    if not (sql or "").upper().startswith("CREATE VIRTUAL")]
counts = {}
for t in tables:
    try:
        counts[t] = con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
    except sqlite3.Error as e:  # e.g. a shadow table of a module this sqlite3 lacks
        counts[t] = f"error: {e}"
json.dump({"db": db, "n_tables": len(tables), "counts": counts}, open(out, "w"), indent=1)
print(f"{db}: {len(tables)} tables counted -> {out}")
