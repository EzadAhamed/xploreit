import sqlite3

conn = sqlite3.connect("database/batch_planner.db")
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

tables = ["trainer", "Course", "calendar_event", "trainer_availablity", "batch", "student", "student_register", "batch_session"]
for table in tables:
    try:
        count = cursor.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"Table: {table} - Rows: {count}")
    except Exception as e:
        print(f"Error querying {table}: {e}")

# Let's inspect some sample data
print("\n--- SAMPLE BATCHES ---")
batches = cursor.execute("SELECT batch_id, batch_code, batch_name, start_date, end_date, status FROM batch LIMIT 5").fetchall()
for b in batches:
    print(dict(b))

print("\n--- SAMPLE TRAINERS ---")
trainers = cursor.execute("SELECT trainer_id, full_name, email FROM trainer LIMIT 5").fetchall()
for t in trainers:
    print(dict(t))

print("\n--- SAMPLE SESSIONS ---")
sessions = cursor.execute("SELECT session_id, batch_id, session_date, status, is_substitute FROM batch_session LIMIT 5").fetchall()
for s in sessions:
    print(dict(s))

conn.close()
