import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_NAME = os.environ.get("BATCH_PLANNER_DB", "batch_planner.db")
DB_PATH = os.path.join(BASE_DIR, "database", DB_NAME)


class BatchModel:

    def get_connection(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def create_batch(self, batch_code, batch_name, course_id, trainer_id,
                     start_date, end_date, slot_type, start_time=None, end_time=None,
                     mode="Offline", location=None, max_capacity=30, enrolled_count=0,
                     status="Upcoming", description=None, created_by=None):
        """
        Inserts a new batch record into the database.
        Returns the auto-generated batch_id.
        """
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO batch (
                batch_code, batch_name, course_id, trainer_id,
                start_date, end_date, slot_type, start_time, end_time,
                mode, location, max_capacity, enrolled_count, status,
                description, created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (batch_code, batch_name, course_id, trainer_id,
              start_date, end_date, slot_type, start_time, end_time,
              mode, location, max_capacity, enrolled_count, status,
              description, created_by))
        conn.commit()
        new_id = cur.lastrowid
        conn.close()
        return new_id

    def get_all_batches(self, status=None, course_id=None, trainer_id=None, mode=None, search=None):
        """
        Fetches all batches joined with Course and Trainer data, with optional filters.
        """
        sql = """
            SELECT 
                b.batch_id, b.batch_code, b.batch_name, b.course_id, b.trainer_id,
                b.start_date, b.end_date, b.slot_type, b.start_time, b.end_time,
                b.mode, b.location, b.max_capacity,
                MAX(b.enrolled_count, (SELECT COUNT(*) FROM student_register sr WHERE sr.batch_id = b.batch_id)) AS enrolled_count,
                CASE 
                    WHEN date('now', 'localtime') < b.start_date THEN 'Upcoming'
                    WHEN date('now', 'localtime') >= b.start_date AND date('now', 'localtime') <= b.end_date THEN 'In Progress'
                    ELSE 'Completed'
                END AS status,
                b.description, b.created_at, b.updated_at, b.created_by, b.updated_by,
                c.course_name,
                c.technology_stack,
                c.duration_days AS course_duration,
                t.full_name AS trainer_name,
                t.email AS trainer_email,
                t.skills AS trainer_skills
            FROM batch b
            LEFT JOIN Course c ON b.course_id = c.id
            LEFT JOIN trainer t ON b.trainer_id = t.trainer_id
            WHERE 1=1
        """
        params = []

        if status:
            if status == 'Upcoming':
                sql += " AND date('now', 'localtime') < b.start_date"
            elif status == 'In Progress':
                sql += " AND date('now', 'localtime') >= b.start_date AND date('now', 'localtime') <= b.end_date"
            elif status == 'Completed':
                sql += " AND date('now', 'localtime') > b.end_date"

        if course_id:
            sql += " AND b.course_id = ?"
            params.append(course_id)

        if trainer_id:
            sql += " AND b.trainer_id = ?"
            params.append(trainer_id)

        if mode:
            sql += " AND b.mode = ?"
            params.append(mode)

        if search:
            like = f"%{search}%"
            sql += " AND (b.batch_code LIKE ? OR b.batch_name LIKE ? OR c.course_name LIKE ? OR t.full_name LIKE ?)"
            params.extend([like, like, like, like])

        sql += " ORDER BY b.batch_id DESC"

        conn = self.get_connection()
        rows = conn.execute(sql, params).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def get_batch_by_id(self, batch_id):
        """
        Retrieves a single batch by batch_id enriched with Course and Trainer data.
        """
        sql = """
            SELECT 
                b.batch_id, b.batch_code, b.batch_name, b.course_id, b.trainer_id,
                b.start_date, b.end_date, b.slot_type, b.start_time, b.end_time,
                b.mode, b.location, b.max_capacity,
                MAX(b.enrolled_count, (SELECT COUNT(*) FROM student_register sr WHERE sr.batch_id = b.batch_id)) AS enrolled_count,
                CASE 
                    WHEN date('now', 'localtime') < b.start_date THEN 'Upcoming'
                    WHEN date('now', 'localtime') >= b.start_date AND date('now', 'localtime') <= b.end_date THEN 'In Progress'
                    ELSE 'Completed'
                END AS status,
                b.description, b.created_at, b.updated_at, b.created_by, b.updated_by,
                c.course_name,
                c.technology_stack,
                c.duration_days AS course_duration,
                t.full_name AS trainer_name,
                t.email AS trainer_email,
                t.skills AS trainer_skills
            FROM batch b
            LEFT JOIN Course c ON b.course_id = c.id
            LEFT JOIN trainer t ON b.trainer_id = t.trainer_id
            WHERE b.batch_id = ?
        """
        conn = self.get_connection()
        row = conn.execute(sql, (batch_id,)).fetchone()
        conn.close()
        return dict(row) if row else None

    def get_batch_by_code(self, batch_code):
        """
        Retrieves a batch record by unique batch_code.
        """
        conn = self.get_connection()
        row = conn.execute("SELECT * FROM batch WHERE batch_code = ?", (batch_code,)).fetchone()
        conn.close()
        return dict(row) if row else None

    def batch_code_exists(self, batch_code, exclude_id=None):
        """
        Checks if a batch code already exists in the system.
        """
        conn = self.get_connection()
        if exclude_id:
            row = conn.execute("SELECT 1 FROM batch WHERE batch_code = ? AND batch_id <> ?", (batch_code, exclude_id)).fetchone()
        else:
            row = conn.execute("SELECT 1 FROM batch WHERE batch_code = ?", (batch_code,)).fetchone()
        conn.close()
        return row is not None

    def update_batch(self, batch_id, batch_name, course_id, trainer_id,
                     start_date, end_date, slot_type, start_time, end_time,
                     mode, location, max_capacity, status, description, updated_by):
        """
        Updates batch details and refreshes updated_at timestamp.
        """
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE batch
            SET batch_name = ?,
                course_id = ?,
                trainer_id = ?,
                start_date = ?,
                end_date = ?,
                slot_type = ?,
                start_time = ?,
                end_time = ?,
                mode = ?,
                location = ?,
                max_capacity = ?,
                status = ?,
                description = ?,
                updated_at = CURRENT_TIMESTAMP,
                updated_by = ?
            WHERE batch_id = ?
        """, (batch_name, course_id, trainer_id, start_date, end_date,
              slot_type, start_time, end_time, mode, location,
              max_capacity, status, description, updated_by, batch_id))
        conn.commit()
        ok = cur.rowcount > 0
        conn.close()
        return ok

    def update_status(self, batch_id, status, updated_by=None):
        """
        Updates the batch status.
        """
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE batch
            SET status = ?,
                updated_at = CURRENT_TIMESTAMP,
                updated_by = ?
            WHERE batch_id = ?
        """, (status, updated_by, batch_id))
        conn.commit()
        ok = cur.rowcount > 0
        conn.close()
        return ok

    def delete_batch(self, batch_id):
        """
        Deletes a batch record from the database.
        """
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM batch WHERE batch_id = ?", (batch_id,))
        conn.commit()
        ok = cur.rowcount > 0
        conn.close()
        return ok

    def increment_enrolled_count(self, batch_id):
        """
        Increments enrolled_count by 1.
        """
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE batch
            SET enrolled_count = enrolled_count + 1,
                updated_at = CURRENT_TIMESTAMP
            WHERE batch_id = ? AND enrolled_count < max_capacity
        """, (batch_id,))
        conn.commit()
        ok = cur.rowcount > 0
        conn.close()
        return ok

    def decrement_enrolled_count(self, batch_id):
        """
        Decrements enrolled_count by 1.
        """
        conn = self.get_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE batch
            SET enrolled_count = enrolled_count - 1,
                updated_at = CURRENT_TIMESTAMP
            WHERE batch_id = ? AND enrolled_count > 0
        """, (batch_id,))
        conn.commit()
        ok = cur.rowcount > 0
        conn.close()
        return ok

    def check_trainer_schedule_conflict(self, trainer_id, slot_type, start_date, end_date, exclude_batch_id=None):
        """
        Checks if a trainer already has an active or upcoming batch in the same slot_type during overlapping dates.
        Returns matching overlapping batch if conflict exists, otherwise None.
        """
        if not trainer_id:
            return None

        sql = """
            SELECT * FROM batch
            WHERE trainer_id = ?
              AND slot_type = ?
              AND status IN ('Upcoming', 'In Progress')
              AND (
                  (start_date <= ? AND end_date >= ?) OR
                  (start_date <= ? AND end_date >= ?) OR
                  (start_date >= ? AND end_date <= ?)
              )
        """
        params = [trainer_id, slot_type, start_date, start_date, end_date, end_date, start_date, end_date]

        if exclude_batch_id:
            sql += " AND batch_id <> ?"
            params.append(exclude_batch_id)

        conn = self.get_connection()
        row = conn.execute(sql, params).fetchone()
        conn.close()
        return dict(row) if row else None

    def check_student_schedule_conflict(self, student_id, slot_type, start_date, end_date, exclude_batch_id=None):
        """
        Checks if a student already has an active or upcoming batch in the same slot_type during overlapping dates.
        Returns matching overlapping batch if conflict exists, otherwise None.
        """
        if not student_id:
            return None

        sql = """
            SELECT b.batch_name, b.slot_type, b.start_date, b.end_date
            FROM student_register sr
            JOIN batch b ON sr.batch_id = b.batch_id
            WHERE sr.student_id = ?
              AND b.slot_type = ?
              AND b.status IN ('Upcoming', 'In Progress')
              AND (
                  (b.start_date <= ? AND b.end_date >= ?) OR
                  (b.start_date <= ? AND b.end_date >= ?) OR
                  (b.start_date >= ? AND b.end_date <= ?)
              )
        """
        params = [student_id, slot_type, start_date, start_date, end_date, end_date, start_date, end_date]

        if exclude_batch_id:
            sql += " AND b.batch_id <> ?"
            params.append(exclude_batch_id)

        conn = self.get_connection()
        row = conn.execute(sql, params).fetchone()
        conn.close()
        return dict(row) if row else None

    def get_statistics(self):
        """
        Computes overall operational statistics for dashboard widgets.
        """
        conn = self.get_connection()
        cur = conn.cursor()
        
        total = cur.execute("SELECT COUNT(*) FROM batch").fetchone()[0] or 0
        active = cur.execute("SELECT COUNT(*) FROM batch WHERE date('now', 'localtime') >= start_date AND date('now', 'localtime') <= end_date").fetchone()[0] or 0
        upcoming = cur.execute("SELECT COUNT(*) FROM batch WHERE date('now', 'localtime') < start_date").fetchone()[0] or 0
        completed = cur.execute("SELECT COUNT(*) FROM batch WHERE date('now', 'localtime') > end_date").fetchone()[0] or 0
        on_hold = 0
        cancelled = 0
        
        enrolled_sum = cur.execute("SELECT SUM(enrolled_count) FROM batch").fetchone()[0] or 0
        capacity_sum = cur.execute("SELECT SUM(max_capacity) FROM batch").fetchone()[0] or 0
        
        utilization = round((enrolled_sum / capacity_sum * 100), 1) if capacity_sum > 0 else 0.0

        conn.close()
        return {
            "total_batches": total,
            "active_batches": active,
            "upcoming_batches": upcoming,
            "completed_batches": completed,
            "on_hold_batches": on_hold,
            "cancelled_batches": cancelled,
            "total_students_enrolled": enrolled_sum,
            "total_capacity": capacity_sum,
            "capacity_utilization": utilization
        }

    def update_enrolled_count(self, batch_id, count):
        conn = self.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("""
                UPDATE batch
                SET enrolled_count = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE batch_id = ?
            """, (count, batch_id))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def get_students_by_course(self, course_id):
        conn = self.get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT s.student_id, s.full_name, s.email, s.phone,
                       sr.register_id, sr.course_id, sr.batch_id, b.batch_code, b.batch_name, b.slot_type
                FROM student_register sr
                JOIN student s ON sr.student_id = s.student_id
                LEFT JOIN batch b ON sr.batch_id = b.batch_id
                WHERE sr.course_id = ?
                ORDER BY s.full_name ASC
            ''', (course_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_student_by_id(self, student_id):
        conn = self.get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT student_id, full_name, email, phone, qualification
                FROM student
                WHERE student_id = ?
            ''', (student_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def check_student_course_enrollment(self, student_id, course_id):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT 1 FROM student_register
                WHERE student_id = ? AND course_id = ?
            ''', (student_id, course_id))
            return cursor.fetchone() is not None
        finally:
            conn.close()

    def get_students_by_batch(self, batch_id):
        conn = self.get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT s.student_id, s.full_name, s.email, s.phone,
                       sr.register_id, sr.course_id, sr.batch_id
                FROM student_register sr
                JOIN student s ON sr.student_id = s.student_id
                WHERE sr.batch_id = ?
                ORDER BY s.full_name ASC
            ''', (batch_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def assign_students_to_batch(self, batch_id, student_ids, course_id):
        if not student_ids:
            return True
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            placeholders = ','.join('?' for _ in student_ids)
            cursor.execute(f'''
                UPDATE student_register
                SET batch_id = ?,
                    status = 'assigned',
                    updated_at = CURRENT_TIMESTAMP
                WHERE student_id IN ({placeholders}) AND course_id = ?
            ''', [batch_id] + student_ids + [course_id])
            conn.commit()
            
            # Sync registration statuses for all modified students
            from models.student_register import StudentRegisterModel
            reg_model = StudentRegisterModel()
            for s_id in student_ids:
                reg_model.sync_registration_statuses(s_id)
                
            return True
        finally:
            conn.close()

    def clear_batch_association(self, batch_id, exclude_student_ids=None):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            # Fetch affected students before clearing association
            if exclude_student_ids:
                placeholders = ','.join('?' for _ in exclude_student_ids)
                cursor.execute(f'''
                    SELECT DISTINCT student_id FROM student_register
                    WHERE batch_id = ? AND student_id NOT IN ({placeholders})
                ''', [batch_id] + exclude_student_ids)
            else:
                cursor.execute('''
                    SELECT DISTINCT student_id FROM student_register
                    WHERE batch_id = ?
                ''', (batch_id,))
            affected_students = [row[0] for row in cursor.fetchall()]

            if exclude_student_ids:
                placeholders = ','.join('?' for _ in exclude_student_ids)
                cursor.execute(f'''
                    UPDATE student_register
                    SET batch_id = NULL,
                        status = 'hold',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE batch_id = ? AND student_id NOT IN ({placeholders})
                ''', [batch_id] + exclude_student_ids)
            else:
                cursor.execute('''
                    UPDATE student_register
                    SET batch_id = NULL,
                        status = 'hold',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE batch_id = ?
                ''', (batch_id,))
            conn.commit()

            # Sync registration statuses for all affected students
            from models.student_register import StudentRegisterModel
            reg_model = StudentRegisterModel()
            for s_id in affected_students:
                reg_model.sync_registration_statuses(s_id)

            return True
        finally:
            conn.close()

    def create_batch_session(self, batch_id, session_date, slot_type, trainer_id, original_trainer_id, is_substitute, status, cancellation_reason=None, is_extended=0, created_by=None):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO batch_session (
                    batch_id, session_date, slot_type, trainer_id, original_trainer_id,
                    is_substitute, status, cancellation_reason, is_extended, created_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (batch_id, session_date, slot_type, trainer_id, original_trainer_id,
                  is_substitute, status, cancellation_reason, is_extended, created_by))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_batch_sessions(self, batch_id):
        conn = self.get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT bs.*, 
                       t.full_name AS trainer_name,
                       ot.full_name AS original_trainer_name
                FROM batch_session bs
                LEFT JOIN trainer t ON bs.trainer_id = t.trainer_id
                LEFT JOIN trainer ot ON bs.original_trainer_id = ot.trainer_id
                WHERE bs.batch_id = ?
                ORDER BY bs.session_date ASC
            """, (batch_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def update_batch_session(self, session_id, trainer_id, is_substitute, status, cancellation_reason, updated_by=None):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE batch_session
                SET trainer_id = ?,
                    is_substitute = ?,
                    status = ?,
                    cancellation_reason = ?,
                    updated_at = CURRENT_TIMESTAMP,
                    updated_by = ?
                WHERE session_id = ?
            """, (trainer_id, is_substitute, status, cancellation_reason, updated_by, session_id))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def delete_future_scheduled_sessions(self, batch_id, from_date):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM batch_session
                WHERE batch_id = ?
                  AND session_date >= ?
                  AND status = 'Scheduled'
            """, (batch_id, from_date))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def check_trainer_session_conflict(self, trainer_id, date_str, slot_type, exclude_batch_id=None):
        """
        Checks if a trainer already has a session scheduled in the same slot_type on a specific date.
        """
        if not trainer_id:
            return None
        sql = """
            SELECT bs.*, b.batch_name
            FROM batch_session bs
            JOIN batch b ON bs.batch_id = b.batch_id
            WHERE bs.trainer_id = ?
              AND bs.session_date = ?
              AND bs.slot_type = ?
              AND bs.status = 'Scheduled'
        """
        params = [trainer_id, date_str, slot_type]
        if exclude_batch_id:
            sql += " AND bs.batch_id <> ?"
            params.append(exclude_batch_id)
            
        conn = self.get_connection()
        row = conn.execute(sql, params).fetchone()
        conn.close()
        return dict(row) if row else None

    def get_active_batches_count_for_trainer(self, trainer_id):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            # Count batches where this trainer is primary and status is In Progress
            cursor.execute("""
                SELECT COUNT(*) FROM batch 
                WHERE trainer_id = ? 
                  AND status = 'In Progress'
            """, (trainer_id,))
            return cursor.fetchone()[0] or 0
        finally:
            conn.close()

    def get_substitute_history(self, batch_id):
        conn = self.get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT bs.*, 
                       t.full_name AS trainer_name,
                       ot.full_name AS original_trainer_name
                FROM batch_session bs
                LEFT JOIN trainer t ON bs.trainer_id = t.trainer_id
                LEFT JOIN trainer ot ON bs.original_trainer_id = ot.trainer_id
                WHERE bs.batch_id = ?
                  AND (bs.is_substitute = 1 OR bs.status IN ('Cancelled', 'Trainer Leave'))
                ORDER BY bs.session_date ASC
            """, (batch_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

