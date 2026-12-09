from pyhive import hive

conn = hive.Connection(
    host="localhost",
    port=10000,
    username="hive",
    database="motogp_dw",
    auth="NONE"
)

cur = conn.cursor()
cur.execute("""
    SELECT rider_name, rider_surname, position, lap_time, team_name
    FROM motogp_live_timing_clean
    ORDER BY position
""")

rows = cur.fetchall()
print("TOTAL CLEAN RECORDS:", len(rows))

for row in rows:
    print(row)

conn.close()
