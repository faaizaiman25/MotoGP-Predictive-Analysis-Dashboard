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
    SELECT rider_id, rider_name, rider_surname
    FROM motogp_live_timing
    WHERE rider_name = 'rider_name'
""")

print("HEADER ROW:", cur.fetchall())

conn.close()
