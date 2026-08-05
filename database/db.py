import sqlite3
import os
import math
import datetime

# Get the current directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Database file path
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "batch_planner.db"))

# Schema file path
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

DATABASE_NAME = DB_PATH


def get_connection():
    """
    Creates and returns a SQLite database connection.
    """

    connection = sqlite3.connect(DATABASE_NAME, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")

    return connection



def run_batch_sessions_migration():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Get all batches
    try:
        batches = cursor.execute("""
            SELECT b.batch_id, b.start_date, b.slot_type, b.trainer_id, c.duration_days
            FROM batch b
            JOIN Course c ON b.course_id = c.id
        """).fetchall()
    except sqlite3.OperationalError:
        # Table might not exist yet during initial schema run
        conn.close()
        return
    
    # Get public holidays
    holidays = set()
    try:
        events = cursor.execute("SELECT date FROM calendar_event WHERE event_type = 'Public Holiday'").fetchall()
        for ev in events:
            holidays.add(ev["date"])
    except sqlite3.OperationalError:
        pass
        
    today_str = datetime.date.today().isoformat()
    
    for b in batches:
        # Check if sessions already exist
        exists = cursor.execute("SELECT 1 FROM batch_session WHERE batch_id = ? LIMIT 1", (b["batch_id"],)).fetchone()
        if exists:
            continue
            
        print(f"Migrating sessions for batch ID {b['batch_id']}")
        
        # Calculate sessions
        try:
            start_date = datetime.date.fromisoformat(b["start_date"])
        except (ValueError, TypeError):
            continue
            
        duration_days = b["duration_days"] or 40
        slot_type = b["slot_type"]
        
        if "Weekend" in slot_type:
            is_weekend_slot = True
        else:
            is_weekend_slot = False
            
        total_sessions = duration_days + 5
        current_date = start_date
        sessions_counted = 0
        
        while sessions_counted < total_sessions:
            weekday = current_date.weekday()
            date_str = current_date.isoformat()
            is_holiday = date_str in holidays
            
            is_class_day = False
            if is_weekend_slot:
                if weekday in (5, 6) and not is_holiday:
                    is_class_day = True
            else:
                if weekday < 5 and not is_holiday:
                    is_class_day = True
                    
            if is_class_day:
                status = "Completed" if date_str < today_str else "Scheduled"
                cursor.execute("""
                    INSERT INTO batch_session (
                        batch_id, session_date, slot_type, trainer_id, original_trainer_id,
                        is_substitute, status, cancellation_reason, is_extended, created_by
                    ) VALUES (?, ?, ?, ?, ?, 0, ?, NULL, 0, 'Migration')
                """, (b["batch_id"], date_str, slot_type, b["trainer_id"], b["trainer_id"], status))
                sessions_counted += 1
                
            current_date += datetime.timedelta(days=1)
            
    conn.commit()
    conn.close()
    print("Batch sessions migration completed.")


def initialize_database():
    """Create database tables from schema.sql"""

    # Check if database needs schema update (migration)
    if os.path.exists(DB_PATH):
        try:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute("PRAGMA table_info(Course)")
            columns = [row[1] for row in cur.fetchall()]
            conn.close()
            if "duration_hours" in columns:
                print("Old schema detected. Re-initializing database...")
                os.remove(DB_PATH)
        except Exception as e:
            print(f"Error checking schema: {e}")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        cursor.executescript(f.read())

    conn.commit()
    conn.close()

    print("Database initialized successfully.")
    run_batch_sessions_migration()


if __name__ == "__main__":
    initialize_database()

