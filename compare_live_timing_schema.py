from pyhive import hive

conn = hive.Connection(
    host="localhost",
    port=10000,
    username="hive",
    database="motogp_dw",
    auth="NONE"
)

cur = conn.cursor()

for table in ["motogp_live_timing_staging", "motogp_live_timing"]:
    print("\nTABLE:", table)
    cur.execute("DESCRIBE " + table)
    for row in cur.fetchall():
        print(row)

conn.close()
