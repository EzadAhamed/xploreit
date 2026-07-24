import sqlite3
from database.db import get_connection

class AssessmentModel:
    # --- Assessment Methods ---
    def create_assessment(self, batch_id, title, description, max_marks, assessment_date, created_by="Admin"):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO assessment (batch_id, title, description, max_marks, assessment_date, created_by, updated_by)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (batch_id, title, description, max_marks, assessment_date, created_by, created_by))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def get_assessment_by_id(self, assessment_id):
        conn = get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT a.assessment_id, a.batch_id, a.title, a.description, a.max_marks, a.assessment_date,
                       a.created_at, a.updated_at, a.created_by, a.updated_by,
                       b.batch_name, b.batch_code
                FROM assessment a
                JOIN batch b ON a.batch_id = b.batch_id
                WHERE a.assessment_id = ?
            ''', (assessment_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_assessments_by_batch(self, batch_id):
        conn = get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT a.assessment_id, a.batch_id, a.title, a.description, a.max_marks, a.assessment_date,
                       a.created_at, a.updated_at, a.created_by, a.updated_by,
                       (SELECT AVG(marks_obtained) FROM student_mark m WHERE m.assessment_id = a.assessment_id) as average_marks
                FROM assessment a
                WHERE a.batch_id = ?
                ORDER BY a.assessment_date DESC
            ''', (batch_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def update_assessment(self, assessment_id, title, description, max_marks, assessment_date, updated_by="Admin"):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE assessment
                SET title = ?, description = ?, max_marks = ?, assessment_date = ?,
                    updated_at = CURRENT_TIMESTAMP, updated_by = ?
                WHERE assessment_id = ?
            ''', (title, description, max_marks, assessment_date, updated_by, assessment_id))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def delete_assessment(self, assessment_id):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM assessment WHERE assessment_id = ?', (assessment_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    # --- Student Mark Methods ---
    def record_student_mark(self, assessment_id, student_id, marks_obtained, remarks=None, created_by="Admin"):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO student_mark (assessment_id, student_id, marks_obtained, remarks, created_by, updated_by)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(assessment_id, student_id) DO UPDATE SET
                    marks_obtained = excluded.marks_obtained,
                    remarks = excluded.remarks,
                    updated_at = CURRENT_TIMESTAMP,
                    updated_by = excluded.updated_by
            ''', (assessment_id, student_id, marks_obtained, remarks, created_by, created_by))
            conn.commit()
            return cursor.lastrowid or True
        except sqlite3.IntegrityError as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def get_marks_by_assessment(self, assessment_id):
        conn = get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT m.mark_id, m.assessment_id, m.student_id, m.marks_obtained, m.remarks,
                       m.created_at, m.updated_at, m.created_by, m.updated_by,
                       s.full_name as student_name
                FROM student_mark m
                JOIN student s ON m.student_id = s.student_id
                WHERE m.assessment_id = ?
                ORDER BY s.full_name ASC
            ''', (assessment_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_marks_by_student(self, student_id):
        conn = get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT m.mark_id, m.assessment_id, m.student_id, m.marks_obtained, m.remarks,
                       a.title as assessment_title, a.max_marks, a.assessment_date,
                       b.batch_name, b.batch_code
                FROM student_mark m
                JOIN assessment a ON m.assessment_id = a.assessment_id
                JOIN batch b ON a.batch_id = b.batch_id
                WHERE m.student_id = ?
                ORDER BY a.assessment_date DESC
            ''', (student_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def delete_student_mark(self, mark_id):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM student_mark WHERE mark_id = ?', (mark_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def get_assessment_stats(self, assessment_id):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT AVG(marks_obtained), MAX(marks_obtained), MIN(marks_obtained), COUNT(mark_id)
                FROM student_mark
                WHERE assessment_id = ?
            ''', (assessment_id,))
            row = cursor.fetchone()
            
            # Fetch max marks to calculate pass rate (>= 50%)
            cursor.execute('SELECT max_marks FROM assessment WHERE assessment_id = ?', (assessment_id,))
            max_marks_row = cursor.fetchone()
            max_marks = max_marks_row[0] if max_marks_row else 100

            cursor.execute('''
                SELECT COUNT(mark_id) FROM student_mark
                WHERE assessment_id = ? AND marks_obtained >= ?
            ''', (assessment_id, max_marks * 0.5))
            passed_count = cursor.fetchone()[0] or 0

            total_count = row[3] or 0
            pass_rate = round((passed_count / total_count * 100), 2) if total_count > 0 else 0.0

            return {
                "average": round(row[0], 2) if row[0] else 0.0,
                "highest": row[1] or 0.0,
                "lowest": row[2] or 0.0,
                "total_graded": total_count,
                "pass_rate": pass_rate
            }
        finally:
            conn.close()
