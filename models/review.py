import sqlite3
from database.db import get_connection

class ReviewModel:
    def create_review(self, batch_id, student_id, trainer_id, reviewer_type, review_target, rating, feedback, created_by="Admin"):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO review (batch_id, student_id, trainer_id, reviewer_type, review_target, rating, feedback, created_by, updated_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (batch_id, student_id, trainer_id, reviewer_type, review_target, rating, feedback, created_by, created_by))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def get_all_reviews(self):
        conn = get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT r.review_id, r.batch_id, r.student_id, r.trainer_id, r.reviewer_type, r.review_target, r.rating, r.feedback,
                       r.created_at, r.updated_at, r.created_by, r.updated_by,
                       b.batch_name, b.batch_code,
                       s.full_name as student_name,
                       t.full_name as trainer_name
                FROM review r
                JOIN batch b ON r.batch_id = b.batch_id
                LEFT JOIN student s ON r.student_id = s.student_id
                LEFT JOIN trainer t ON r.trainer_id = t.trainer_id
                ORDER BY r.review_id DESC
            ''')
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_reviews_by_batch(self, batch_id, review_target=None):
        conn = get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            query = '''
                SELECT r.review_id, r.batch_id, r.student_id, r.trainer_id, r.reviewer_type, r.review_target, r.rating, r.feedback,
                       r.created_at, r.updated_at, r.created_by, r.updated_by,
                       b.batch_name, b.batch_code,
                       s.full_name as student_name,
                       t.full_name as trainer_name
                FROM review r
                JOIN batch b ON r.batch_id = b.batch_id
                LEFT JOIN student s ON r.student_id = s.student_id
                LEFT JOIN trainer t ON r.trainer_id = t.trainer_id
                WHERE r.batch_id = ?
            '''
            params = [batch_id]
            if review_target:
                query += ' AND r.review_target = ?'
                params.append(review_target)
            query += ' ORDER BY r.review_id DESC'
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_reviews_about_student(self, student_id):
        conn = get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT r.review_id, r.batch_id, r.student_id, r.trainer_id, r.reviewer_type, r.review_target, r.rating, r.feedback,
                       r.created_at, r.updated_at, r.created_by, r.updated_by,
                       b.batch_name, b.batch_code,
                       s.full_name as student_name,
                       t.full_name as trainer_name
                FROM review r
                JOIN batch b ON r.batch_id = b.batch_id
                LEFT JOIN student s ON r.student_id = s.student_id
                LEFT JOIN trainer t ON r.trainer_id = t.trainer_id
                WHERE r.student_id = ? AND r.review_target = 'Student'
                ORDER BY r.review_id DESC
            ''', (student_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_reviews_about_trainer(self, trainer_id):
        conn = get_connection()
        try:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT r.review_id, r.batch_id, r.student_id, r.trainer_id, r.reviewer_type, r.review_target, r.rating, r.feedback,
                       r.created_at, r.updated_at, r.created_by, r.updated_by,
                       b.batch_name, b.batch_code,
                       s.full_name as student_name,
                       t.full_name as trainer_name
                FROM review r
                JOIN batch b ON r.batch_id = b.batch_id
                LEFT JOIN student s ON r.student_id = s.student_id
                LEFT JOIN trainer t ON r.trainer_id = t.trainer_id
                WHERE r.trainer_id = ? AND r.review_target = 'Trainer'
                ORDER BY r.review_id DESC
            ''', (trainer_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_review_statistics(self, batch_id=None, trainer_id=None):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            query = 'SELECT AVG(rating), COUNT(review_id) FROM review WHERE 1=1'
            params = []
            if batch_id:
                query += ' AND batch_id = ?'
                params.append(batch_id)
            if trainer_id:
                query += ' AND trainer_id = ? AND review_target = \'Trainer\''
                params.append(trainer_id)

            cursor.execute(query, params)
            row = cursor.fetchone()
            return {
                "average_rating": round(row[0], 2) if row[0] else 0.0,
                "total_reviews": row[1] or 0
            }
        finally:
            conn.close()

    def update_review(self, review_id, rating, feedback, updated_by="Admin"):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE review
                SET rating = ?, feedback = ?, updated_at = CURRENT_TIMESTAMP, updated_by = ?
                WHERE review_id = ?
            ''', (rating, feedback, updated_by, review_id))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def delete_review(self, review_id):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM review WHERE review_id = ?', (review_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
