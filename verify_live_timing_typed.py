from pyhive import hive

conn = hive.Connection(
    host="localhost",
    port=10000,
    username="hive",
    database="motogp_dw",
    auth="NONE"
)

cur = conn.cursor()

print("=== ORC SCHEMA ===")
cur.execute("DESCRIBE motogp_live_timing_typed")
for row in cur.fetchall():
    print(row)

print("\n=== RECORD COUNT ===")
cur.execute("SELECT COUNT(*) FROM motogp_live_timing_typed")
print("TOTAL:", cur.fetchone()[0])

print("\n=== RIDER LEADERBOARD ===")
cur.execute("""
SELECT rider_name, rider_surname, position, lap_time, team_name
FROM motogp_live_timing_typed
ORDER BY position ASC
LIMIT 10
""")

for row in cur.fetchall():
    print(row)

conn.close()
