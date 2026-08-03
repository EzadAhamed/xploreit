import sqlite3
from database.db import get_connection

class StudentAttendanceModel:
    def record_attendance(self, student_id, batch_id, date, status, remarks=None, created_by="Admin"):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO student_attendance (student_id, batch_id, date, status, remarks, created_by, updated_by)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_id, batch_id, date) DO UPDATE SET
                    status = excluded.status,
                    remarks = excluded.remarks,
                    updated_at = CURRENT_TIMESTAMP,
                    updated_by = excluded.updated_by
            ''', (student_id, batch_id, date, status, remarks, created_by, created_by))
            conn.commit()
            return cursor.lastrowid or True
        except sqlite3.IntegrityError as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def record_attendance_bulk(self, records):
        """
        records is a list of tuples: (student_id, batch_id, date, status, remarks, created_by, updated_by)
        """
        if not records:
            return True
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.executemany('''
                INSERT INTO student_attendance (student_id, batch_id, date, status, remarks, created_by, updated_by)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_id, batch_id, date) DO UPDATE SET
                    status = excluded.status,
                    remarks = excluded.remarks,
                    updated_at = CURRENT_TIMESTAMP,
                    updated_by = excluded.updated_by
            ''', records)
            conn.commit()
            return True
        except sqlite3.IntegrityError as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def get_attendance_by_batch_and_date(self, batch_id, date):
        conn = get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT a.attendance_id, a.student_id, a.batch_id, a.date, a.status, a.remarks,
                       s.full_name as student_name
                FROM student_attendance a
                JOIN student s ON a.student_id = s.student_id
                WHERE a.batch_id = ? AND a.date = ?
            ''', (batch_id, date))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_student_attendance_history(self, student_id):
        conn = get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT a.attendance_id, a.student_id, a.batch_id, a.date, a.status, a.remarks,
                       b.batch_name, b.batch_code
                FROM student_attendance a
                JOIN batch b ON a.batch_id = b.batch_id
                WHERE a.student_id = ?
                ORDER BY a.date DESC
            ''', (student_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_attendance_stats_by_batch(self, batch_id):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            # Get total sessions held for this batch
            cursor.execute('''
                SELECT COUNT(DISTINCT date) FROM student_attendance WHERE batch_id = ?
            ''', (batch_id,))
            total_sessions = cursor.fetchone()[0] or 0

            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT s.student_id, s.full_name as student_name,
                       COUNT(CASE WHEN a.status = 'Present' THEN 1 END) as present_count,
                       COUNT(CASE WHEN a.status = 'Absent' THEN 1 END) as absent_count,
                       COUNT(CASE WHEN a.status = 'Late' THEN 1 END) as late_count,
                       COUNT(CASE WHEN a.status = 'Excused' THEN 1 END) as excused_count
                FROM student s
                JOIN student_register r ON s.student_id = r.student_id
                LEFT JOIN student_attendance a ON s.student_id = a.student_id AND a.batch_id = ?
                WHERE r.batch_id = ?
                GROUP BY s.student_id
            ''', (batch_id, batch_id))
            students_stats = [dict(row) for row in cursor.fetchall()]
            return {
                "total_sessions": total_sessions,
                "students": students_stats
            }
        finally:
            conn.close()

    def delete_attendance(self, attendance_id):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM student_attendance WHERE attendance_id = ?', (attendance_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def get_consecutive_absences(self, batch_id, threshold=3):
        """
        Retrieves students in a batch who have been absent for the last N sessions.
        """
        conn = get_connection()
        try:
            cursor = conn.cursor()
            # Get all dates with attendance for this batch, sorted descending
            cursor.execute('''
                SELECT DISTINCT date FROM student_attendance
                WHERE batch_id = ?
                ORDER BY date DESC
            ''', (batch_id,))
            dates = [row[0] for row in cursor.fetchall()]
            
            if len(dates) < threshold:
                return []
                
            recent_dates = dates[:threshold]
            
            # Find students who are 'Absent' on all of these recent dates
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            placeholders = ",".join(["?"] * threshold)
            cursor.execute(f'''
                SELECT s.student_id, s.full_name as student_name, s.email, s.phone
                FROM student s
                JOIN student_register r ON s.student_id = r.student_id
                WHERE r.batch_id = ? AND s.student_id IN (
                    SELECT student_id FROM student_attendance
                    WHERE batch_id = ? AND date IN ({placeholders}) AND status = 'Absent'
                    GROUP BY student_id
                    HAVING COUNT(DISTINCT date) = ?
                )
            ''', (batch_id, batch_id, *recent_dates, threshold))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
