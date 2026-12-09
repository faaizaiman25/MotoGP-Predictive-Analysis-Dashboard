from pyhive import hive

conn = hive.Connection(
    host="localhost",
    port=10000,
    username="hive",
    database="motogp_dw",
    auth="NONE"
)

cur = conn.cursor()
cur.execute("DESCRIBE motogp_live_timing_clean")

for row in cur.fetchall():
    print(row)

conn.close()
